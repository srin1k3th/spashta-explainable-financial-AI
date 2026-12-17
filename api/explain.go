package main

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"strings"
	"time"

	credit "github.com/srin1k3th/k_hacks_finals/loans/core"
)

type narrator struct {
	endpoint string
	model    string
	client   *http.Client
}

func newNarrator(baseURL, model string) *narrator {
	if baseURL == "" || model == "" {
		return nil
	}
	return &narrator{endpoint: strings.TrimRight(baseURL, "/") + "/chat/completions",
		model: model, client: &http.Client{Timeout: 18 * time.Second}}
}

type message struct {
	Role    string `json:"role"`
	Content string `json:"content"`
}

type completionRequest struct {
	Model          string    `json:"model"`
	Messages       []message `json:"messages"`
	ResponseFormat any       `json:"response_format"`
	MaxTokens      int       `json:"max_tokens"`
	Temperature    float64   `json:"temperature"`
}

type presentation struct {
	ReasonStyle *int `json:"reason_style"`
	PlanStyle   *int `json:"plan_style"`
}

type narrative struct {
	Source  string   `json:"source"`
	Summary string   `json:"summary"`
	Reasons []string `json:"reasons"`
	Plan    []string `json:"improvement_plan"`
}

func (n *narrator) choose(ctx context.Context, a credit.Assessment, lang string) (presentation, error) {
	// Send the decision facts needed for copy only. Omit identity, source records and scores that do not need phrasing.
	facts := struct {
		Language string             `json:"language"`
		Source   string             `json:"model_source,omitempty"`
		Decision string             `json:"decision"`
		Reasons  []credit.Reason    `json:"tested_reasons"`
		Options  []credit.Option    `json:"tested_improvement_options"`
		Probes   []credit.BankProbe `json:"observed_bank_probes,omitempty"`
	}{Language: lang, Source: a.Source, Decision: a.Decision, Reasons: a.Reasons, Options: a.Options}
	if a.Bank != nil {
		facts.Probes = a.Bank.Probes
	}
	content, err := json.Marshal(facts)
	if err != nil {
		return presentation{}, err
	}
	enum := map[string]any{"type": "integer", "enum": []int{0, 1}}
	format := map[string]any{"type": "json_schema", "json_schema": map[string]any{
		"name": "explanation_choices", "strict": true, "schema": map[string]any{
			"type": "object", "additionalProperties": false, "required": []string{"reason_style", "plan_style"},
			"properties": map[string]any{"reason_style": enum, "plan_style": enum},
		},
	}}
	body, err := json.Marshal(completionRequest{
		Model: n.model, MaxTokens: 160, ResponseFormat: format,
		Messages: []message{
			{"system", "Present these simulated credit decision facts. If there are observed_bank_probes, only bank_reply is an observed response; surrogate_prediction is an estimate, and bank No cannot establish a private rejection reason. Choose reason_style 1 for a concise direct explanation if one reason dominates, otherwise 0. Choose plan_style 1 for action-first guidance if there is a disputed record or a tested option passes the limit, otherwise 0. Return only JSON with the two binary selections. The app supplies applicant wording and policy caveats."},
			{"user", string(content)},
		},
	})
	if err != nil {
		return presentation{}, err
	}
	req, err := http.NewRequestWithContext(ctx, http.MethodPost, n.endpoint, bytes.NewReader(body))
	if err != nil {
		return presentation{}, err
	}
	req.Header.Set("Content-Type", "application/json")
	response, err := n.client.Do(req)
	if err != nil {
		return presentation{}, err
	}
	defer response.Body.Close()
	if response.StatusCode != http.StatusOK {
		return presentation{}, fmt.Errorf("local LLM status %d", response.StatusCode)
	}
	var completion struct {
		Choices []struct {
			Message message `json:"message"`
		} `json:"choices"`
	}
	if err := json.NewDecoder(io.LimitReader(response.Body, 64<<10)).Decode(&completion); err != nil {
		return presentation{}, err
	}
	if len(completion.Choices) != 1 {
		return presentation{}, errors.New("expected one LLM answer")
	}
	decoder := json.NewDecoder(strings.NewReader(completion.Choices[0].Message.Content))
	decoder.DisallowUnknownFields()
	var picked presentation
	if err := decoder.Decode(&picked); err != nil {
		return presentation{}, err
	}
	if decoder.Decode(new(any)) != io.EOF || picked.ReasonStyle == nil || picked.PlanStyle == nil ||
		*picked.ReasonStyle < 0 || *picked.ReasonStyle > 1 || *picked.PlanStyle < 0 || *picked.PlanStyle > 1 {
		return presentation{}, errors.New("invalid LLM presentation choices")
	}
	return picked, nil
}

func explain(ctx context.Context, n *narrator, a credit.Assessment, lang string) narrative {
	output := narrative{Source: "template", Reasons: []string{}, Plan: []string{}}
	reasonStyle, planStyle := 0, 0
	if n != nil && (a.Decision == "declined" || a.Decision == "bank_no") {
		if chosen, err := n.choose(ctx, a, lang); err == nil {
			output.Source = "llm"
			reasonStyle, planStyle = *chosen.ReasonStyle, *chosen.PlanStyle
		}
	}
	copy := explanationCopy[lang]
	output.Summary = copy[a.Decision][reasonStyle]
	if a.Bank != nil {
		return explainBank(output, a.Bank, copy, planStyle)
	}
	for _, reason := range a.Reasons {
		output.Reasons = append(output.Reasons, copy[reason.Code][reasonStyle])
	}
	for _, option := range a.Options {
		line := copy[option.Code][planStyle]
		if option.Target > 0 {
			line = fmt.Sprintf(line, option.Target)
		}
		output.Plan = append(output.Plan, line+" "+copy["option_"+option.Outcome][0])
	}
	return output
}

func explainBank(output narrative, trace *credit.BankTrace, copy map[string][2]string, style int) narrative {
	if trace.BaselineReply == "yes" {
		return output
	}
	output.Reasons = append(output.Reasons, copy["bank_scope"][0])
	seen := make(map[string]bool)
	for _, probe := range trace.Probes {
		if probe.BankReply != "yes" || seen[probe.Code] {
			continue
		}
		seen[probe.Code] = true
		line := copy[probe.Code][style]
		switch probe.Code {
		case "bank_shorter_term":
			line = fmt.Sprintf(line, probe.Term)
		case "bank_lower_amount":
			line = fmt.Sprintf(line, probe.LoanAmount)
		case "bank_lower_dti":
			line = fmt.Sprintf(line, *probe.DTIPercent)
		case "bank_term_and_amount":
			line = fmt.Sprintf(line, probe.Term, probe.LoanAmount)
		case "bank_term_and_dti":
			line = fmt.Sprintf(line, probe.Term, *probe.DTIPercent)
		}
		output.Plan = append(output.Plan, line)
		if len(output.Plan) == 3 {
			break
		}
	}
	if len(output.Plan) == 0 {
		output.Plan = append(output.Plan, copy["bank_no_flip"][0])
	}
	return output
}

var explanationCopy = map[string]map[string][2]string{
	"en": {
		"bank_yes":                      {"The simulated bank returned Yes for these exact inputs."},
		"bank_no":                       {"The simulated bank returned No for this application.", "The original application received No from the simulated bank."},
		"bank_scope":                    {"The bank supplies a binary reply. Each change below was tested by sending a separate application to the same simulated bank."},
		"bank_no_flip":                  {"All tested variations of this application received No."},
		"bank_shorter_term":             {"Changing only the term to %d months returned Yes.", "A %d-month term returned Yes with the other inputs held fixed."},
		"bank_lower_amount":             {"Changing only the request to $%d returned Yes.", "The same application with a $%d request returned Yes."},
		"bank_lower_dti":                {"Changing only debt-to-income to %.2f%% returned Yes.", "The same application with a debt-to-income ratio of %.2f%% returned Yes."},
		"bank_term_and_amount":          {"The %d-month, $%d scenario returned Yes.", "The bank returned Yes when the term was %d months and the request was $%d."},
		"bank_term_and_dti":             {"The %d-month scenario with %.2f%% debt-to-income returned Yes.", "The bank returned Yes for a %d-month term and %.2f%% debt-to-income together."},
		"declined":                      {"The application was declined because its estimated risk exceeded the demo model’s limit.", "The demo model declined the application. Here are the factors that raised its risk estimate."},
		"threshold_passed":              {"The application met the demo model’s risk limit. The lender still makes the final decision."},
		"policy_review_required":        {"A separate policy check still requires a reviewer."},
		"option_threshold_still_failed": {"The test lowered estimated risk, but it remained above the model’s limit."},
		"option_threshold_passed":       {"If this change is confirmed, the revised application would meet the demo model’s risk limit. The lender still makes the final decision."},
		"option_policy_review_required": {"The change would meet the model’s limit. A separate policy check would still require review."},
		"credit_score":                  {"Your credit score raised the risk estimate relative to the demo reference.", "The credit score was below the model’s comparison value and increased estimated risk."},
		"late_payment":                  {"The late-payment entry was a tested contributor to estimated risk.", "The model’s estimated risk fell when we tested removing the reported late payment."},
		"monthly_obligations":           {"Existing debt payments and the proposed installment were high relative to income.", "The monthly payments compared with income increased the model’s risk estimate."},
		"dispute_credit_entry":          {"The bank statement supports a correction request for the disputed payment.", "Ask the lender to review the late-payment entry using the matching bank statement."},
		"lower_loan_amount":             {"We tested a smaller request of ₹%d.", "If a smaller loan meets your needs, consider requesting ₹%d."},
		"lower_monthly_debt":            {"We tested monthly debt payments of ₹%d.", "If your monthly debt payments fall to ₹%d, ask the lender to reassess."},
	},
	"ta": {
		"bank_yes":                      {"இந்த விவரங்களுடன் மாதிரி வங்கி ஆம் என்று பதிலளித்தது."},
		"bank_no":                       {"இந்த விண்ணப்பத்திற்கு மாதிரி வங்கி இல்லை என்று பதிலளித்தது.", "மாதிரி வங்கி அசல் விண்ணப்பத்திற்கு இல்லை என்று பதிலளித்தது."},
		"bank_scope":                    {"வங்கி ஆம் அல்லது இல்லை என்று பதிலளிக்கிறது. கீழுள்ள ஒவ்வொரு மாற்றமும் அதே மாதிரி வங்கியில் தனியாகச் சோதிக்கப்பட்டது."},
		"bank_no_flip":                  {"சோதித்த எல்லா மாற்றங்களுக்கும் மாதிரி வங்கி இல்லை என்று பதிலளித்தது."},
		"bank_shorter_term":             {"கடன் காலத்தை மட்டும் %d மாதங்களாக மாற்றியபோது ஆம் என்ற பதில் கிடைத்தது.", "மற்ற விவரங்கள் மாறாமல் %d மாதக் காலத்திற்கு ஆம் என்ற பதில் கிடைத்தது."},
		"bank_lower_amount":             {"கடன் தொகையை மட்டும் $%d ஆக மாற்றியபோது ஆம் என்ற பதில் கிடைத்தது.", "$%d கோரிய அதே விண்ணப்பத்திற்கு ஆம் என்ற பதில் கிடைத்தது."},
		"bank_lower_dti":                {"கடன்-வருமான விகிதத்தை மட்டும் %.2f%% ஆக மாற்றியபோது ஆம் என்ற பதில் கிடைத்தது.", "%.2f%% கடன்-வருமான விகிதம் கொண்ட அதே விண்ணப்பத்திற்கு ஆம் என்ற பதில் கிடைத்தது."},
		"bank_term_and_amount":          {"%d மாதக் காலமும் $%d கடன் தொகையும் உள்ள சோதனைக்கு ஆம் என்ற பதில் கிடைத்தது.", "%d மாதக் காலமும் $%d தொகையும் சேர்த்துச் சோதித்தபோது வங்கி ஆம் என்றது."},
		"bank_term_and_dti":             {"%d மாதக் காலமும் %.2f%% கடன்-வருமான விகிதமும் உள்ள சோதனைக்கு ஆம் என்ற பதில் கிடைத்தது.", "%d மாதக் காலமும் %.2f%% கடன்-வருமான விகிதமும் சேர்த்துச் சோதித்தபோது வங்கி ஆம் என்றது."},
		"declined":                      {"மாதிரி கணித்த இடர் அதன் வரம்பை மீறியதால் விண்ணப்பம் நிராகரிக்கப்பட்டது.", "மாதிரி விண்ணப்பத்தை நிராகரித்தது. இடர் மதிப்பை உயர்த்திய காரணங்கள் கீழே உள்ளன."},
		"threshold_passed":              {"இந்தக் கணிப்பு மாதிரியின் இடர் வரம்புக்குள் வந்தது. இறுதி முடிவைக் கடன் வழங்குநர் எடுப்பார்."},
		"policy_review_required":        {"தனி கடன் விதியின்படி அதிகாரியின் ஆய்வு தேவை."},
		"option_threshold_still_failed": {"கணித்த இடர் குறைந்தாலும் மாதிரியின் வரம்பை விட அதிகமாகவே இருந்தது."},
		"option_threshold_passed":       {"இந்த மாற்றம் உறுதிசெய்யப்பட்டால், திருத்திய விண்ணப்பம் மாதிரியின் இடர் வரம்புக்குள் வரும். இறுதி முடிவைக் கடன் வழங்குநர் எடுப்பார்."},
		"option_policy_review_required": {"இந்த மாற்றத்திற்குப் பிறகு இடர் மாதிரியின் வரம்புக்குள் வரும். தனிக் கடன் விதியின்படி ஆய்வு தேவை."},
		"credit_score":                  {"ஒப்பீட்டு மதிப்பைவிடக் குறைந்த கடன் மதிப்பெண் கணித்த இடரை உயர்த்தியது.", "குறைந்த கடன் மதிப்பெண்ணால் மாதிரி அதிக இடரைக் கணித்தது."},
		"late_payment":                  {"தாமதத் தவணைப் பதிவு இடர் மதிப்பைப் பாதித்தது.", "தாமதத் தவணைப் பதிவை நீக்கிச் சோதித்தபோது கணித்த இடர் குறைந்தது."},
		"monthly_obligations":           {"வருமானத்துடன் ஒப்பிடும்போது மாதத் தவணைகள் அதிகமாக இருந்தன.", "வருமானத்துடன் ஒப்பிடும் மாதத் தவணைகள் கணித்த இடரை உயர்த்தின."},
		"dispute_credit_entry":          {"தவணைப் பதிவைத் திருத்தக் கோர வங்கி அறிக்கையில் ஆதாரம் உள்ளது.", "பொருந்தும் வங்கி அறிக்கையைக் காட்டி தாமதப் பதிவை ஆய்வு செய்யக் கோருங்கள்."},
		"lower_loan_amount":             {"₹%d என்ற குறைந்த கடன் தொகையைச் சோதித்தோம்.", "குறைந்த தொகை போதுமானால் ₹%d கடனாகக் கோரலாம்."},
		"lower_monthly_debt":            {"மாதக் கடன் செலுத்தல் ₹%d என்ற நிலையைக் கணக்கிட்டோம்.", "உங்கள் மாதக் கடன் செலுத்தல் ₹%d ஆகக் குறைந்தால் மறுஆய்வு கோரலாம்."},
	},
}
