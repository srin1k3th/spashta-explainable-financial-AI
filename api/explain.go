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
		Language string          `json:"language"`
		Source   string          `json:"model_source,omitempty"`
		Decision string          `json:"decision"`
		Reasons  []credit.Reason `json:"tested_reasons"`
		Options  []credit.Option `json:"tested_improvement_options"`
	}{lang, a.Source, a.Decision, a.Reasons, a.Options}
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
			{"system", "Present these synthetic credit decision facts. Choose reason_style 1 for a concise direct explanation if one reason dominates, otherwise 0. Choose plan_style 1 for action-first guidance if there is a disputed record or a tested option passes the limit, otherwise 0. Return only JSON with the two binary selections. The app supplies applicant wording and policy caveats."},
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
	if n != nil && (a.Decision == "declined" || a.Decision == "simulated_decline") {
		if chosen, err := n.choose(ctx, a, lang); err == nil {
			output.Source = "llm"
			reasonStyle, planStyle = *chosen.ReasonStyle, *chosen.PlanStyle
		}
	}
	copy := explanationCopy[lang]
	output.Summary = copy[a.Decision][reasonStyle]
	for _, reason := range a.Reasons {
		output.Reasons = append(output.Reasons, copy[reason.Code][reasonStyle])
	}
	for _, option := range a.Options {
		line := copy[option.Code][planStyle]
		switch {
		case option.Target > 0:
			line = fmt.Sprintf(line, option.Target)
		case option.TargetUSD > 0:
			line = fmt.Sprintf(line, option.TargetUSD)
		case option.TargetDTIPercent != nil:
			line = fmt.Sprintf(line, *option.TargetDTIPercent)
		}
		output.Plan = append(output.Plan, line+" "+copy["option_"+option.Outcome][0])
	}
	return output
}

var explanationCopy = map[string]map[string][2]string{
	"en": {
		"simulated_decline":               {"The estimated charge-off risk is at or above the demo cutoff.", "This application would be declined at the demo cutoff. Here are the strongest tested reasons."},
		"below_demo_cutoff":               {"The estimated charge-off risk is below the demo cutoff."},
		"lc_fico":                         {"The FICO score raised risk compared with the training sample reference.", "The lower FICO score contributed to the model’s risk estimate."},
		"lc_income":                       {"Annual income raised modeled risk relative to the training sample reference.", "The income entered was lower than the comparison level and raised estimated risk."},
		"lc_dti":                          {"Debt payments took up a larger share of income than in the model comparison.", "The model estimated higher risk because the debt-to-income ratio was above the training reference."},
		"lc_loan_amount":                  {"The requested amount raised estimated risk relative to the training reference.", "The loan amount contributed to the model’s risk estimate."},
		"lc_term":                         {"The 60-month term carried more estimated risk than the 36-month comparison.", "The model estimated lower risk when it tested a 36-month term."},
		"lc_lower_amount":                 {"We tested reducing the requested amount to $%d.", "If a smaller loan meets your needs, compare a request for $%d."},
		"lc_lower_dti":                    {"We tested a debt-to-income ratio of %.2f%%.", "If your debt-to-income ratio falls to %.2f%%, you can compare the revised application."},
		"option_lc_cutoff_still_exceeded": {"The estimate fell and remained at or above the demo cutoff."},
		"option_lc_below_cutoff":          {"This scenario fell below the demo cutoff. A lender would still make its own decision."},
		"declined":                        {"The application was declined because its estimated risk exceeded the demo model’s limit.", "The demo model declined the application. Here are the factors that raised its risk estimate."},
		"threshold_passed":                {"The application met the demo model’s risk limit. The lender still makes the final decision."},
		"policy_review_required":          {"A separate policy check still requires a reviewer."},
		"option_threshold_still_failed":   {"The test lowered estimated risk, but it remained above the model’s limit."},
		"option_threshold_passed":         {"If this change is confirmed, the revised application would meet the demo model’s risk limit. The lender still makes the final decision."},
		"option_policy_review_required":   {"The change would meet the model’s limit. A separate policy check would still require review."},
		"credit_score":                    {"Your credit score raised the risk estimate relative to the demo reference.", "The credit score was below the model’s comparison value and increased estimated risk."},
		"late_payment":                    {"The late-payment entry was a tested contributor to estimated risk.", "The model’s estimated risk fell when we tested removing the reported late payment."},
		"monthly_obligations":             {"Existing debt payments and the proposed installment were high relative to income.", "The monthly payments compared with income increased the model’s risk estimate."},
		"dispute_credit_entry":            {"The bank statement supports a correction request for the disputed payment.", "Ask the lender to review the late-payment entry using the matching bank statement."},
		"lower_loan_amount":               {"We tested a smaller request of ₹%d.", "If a smaller loan meets your needs, consider requesting ₹%d."},
		"lower_monthly_debt":              {"We tested monthly debt payments of ₹%d.", "If your monthly debt payments fall to ₹%d, ask the lender to reassess."},
	},
	"ta": {
		"simulated_decline":               {"கடன் இழப்பு இடர் மதிப்பு இந்தச் சோதனை வரம்பை எட்டியது அல்லது கடந்தது.", "இந்தச் சோதனை வரம்பின்படி விண்ணப்பம் நிராகரிக்கப்படும். முக்கியக் காரணங்கள் கீழே உள்ளன."},
		"below_demo_cutoff":               {"கடன் இழப்பு இடர் மதிப்பு இந்தச் சோதனை வரம்புக்குக் கீழே உள்ளது."},
		"lc_fico":                         {"ஒப்பீட்டில் FICO மதிப்பெண் கணித்த இடரை உயர்த்தியது.", "குறைந்த FICO மதிப்பெண் கணித்த இடரை உயர்த்தியது."},
		"lc_income":                       {"ஒப்பீட்டில் ஆண்டு வருமானம் கணித்த இடரை உயர்த்தியது.", "ஒப்பீட்டைவிடக் குறைந்த வருமானம் கணித்த இடரை உயர்த்தியது."},
		"lc_dti":                          {"வருமானத்தில் கடன் செலுத்தலின் பங்கு ஒப்பீட்டைவிட அதிகம்.", "அதிக கடன்-வருமான விகிதத்தால் மாதிரி அதிக இடரைக் கணித்தது."},
		"lc_loan_amount":                  {"கோரிய கடன் தொகை ஒப்பீட்டில் கணித்த இடரை உயர்த்தியது.", "கடன் தொகை கணித்த இடரைப் பாதித்தது."},
		"lc_term":                         {"36 மாதங்களுடன் ஒப்பிட்டபோது 60 மாதக் காலத்திற்கு இடர் அதிகம்.", "36 மாதக் காலத்தைச் சோதித்தபோது இடர் மதிப்பு குறைந்தது."},
		"lc_lower_amount":                 {"கடன் தொகையை $%d ஆகக் குறைத்துச் சோதித்தோம்.", "குறைந்த தொகை போதுமானால் $%d கோரிக்கையை ஒப்பிட்டுப் பார்க்கலாம்."},
		"lc_lower_dti":                    {"%.2f%% கடன்-வருமான விகிதத்தைச் சோதித்தோம்.", "விகிதம் %.2f%% ஆகக் குறைந்தால் திருத்திய விண்ணப்பத்தை ஒப்பிட்டுப் பார்க்கலாம்."},
		"option_lc_cutoff_still_exceeded": {"இடர் குறைந்தாலும் சோதனை வரம்பை எட்டியது அல்லது கடந்தது."},
		"option_lc_below_cutoff":          {"இந்தச் சோதனையில் இடர் வரம்புக்குக் கீழே வந்தது. இறுதி முடிவைக் கடன் வழங்குநர் எடுப்பார்."},
		"declined":                        {"மாதிரி கணித்த இடர் அதன் வரம்பை மீறியதால் விண்ணப்பம் நிராகரிக்கப்பட்டது.", "மாதிரி விண்ணப்பத்தை நிராகரித்தது. இடர் மதிப்பை உயர்த்திய காரணங்கள் கீழே உள்ளன."},
		"threshold_passed":                {"இந்தக் கணிப்பு மாதிரியின் இடர் வரம்புக்குள் வந்தது. இறுதி முடிவைக் கடன் வழங்குநர் எடுப்பார்."},
		"policy_review_required":          {"தனி கடன் விதியின்படி அதிகாரியின் ஆய்வு தேவை."},
		"option_threshold_still_failed":   {"கணித்த இடர் குறைந்தாலும் மாதிரியின் வரம்பை விட அதிகமாகவே இருந்தது."},
		"option_threshold_passed":         {"இந்த மாற்றம் உறுதிசெய்யப்பட்டால், திருத்திய விண்ணப்பம் மாதிரியின் இடர் வரம்புக்குள் வரும். இறுதி முடிவைக் கடன் வழங்குநர் எடுப்பார்."},
		"option_policy_review_required":   {"இந்த மாற்றத்திற்குப் பிறகு இடர் மாதிரியின் வரம்புக்குள் வரும். தனிக் கடன் விதியின்படி ஆய்வு தேவை."},
		"credit_score":                    {"ஒப்பீட்டு மதிப்பைவிடக் குறைந்த கடன் மதிப்பெண் கணித்த இடரை உயர்த்தியது.", "குறைந்த கடன் மதிப்பெண்ணால் மாதிரி அதிக இடரைக் கணித்தது."},
		"late_payment":                    {"தாமதத் தவணைப் பதிவு இடர் மதிப்பைப் பாதித்தது.", "தாமதத் தவணைப் பதிவை நீக்கிச் சோதித்தபோது கணித்த இடர் குறைந்தது."},
		"monthly_obligations":             {"வருமானத்துடன் ஒப்பிடும்போது மாதத் தவணைகள் அதிகமாக இருந்தன.", "வருமானத்துடன் ஒப்பிடும் மாதத் தவணைகள் கணித்த இடரை உயர்த்தின."},
		"dispute_credit_entry":            {"தவணைப் பதிவைத் திருத்தக் கோர வங்கி அறிக்கையில் ஆதாரம் உள்ளது.", "பொருந்தும் வங்கி அறிக்கையைக் காட்டி தாமதப் பதிவை ஆய்வு செய்யக் கோருங்கள்."},
		"lower_loan_amount":               {"₹%d என்ற குறைந்த கடன் தொகையைச் சோதித்தோம்.", "குறைந்த தொகை போதுமானால் ₹%d கடனாகக் கோரலாம்."},
		"lower_monthly_debt":              {"மாதக் கடன் செலுத்தல் ₹%d என்ற நிலையைக் கணக்கிட்டோம்.", "உங்கள் மாதக் கடன் செலுத்தல் ₹%d ஆகக் குறைந்தால் மறுஆய்வு கோரலாம்."},
	},
}
