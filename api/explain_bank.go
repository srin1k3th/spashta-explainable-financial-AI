package main

import (
	"fmt"
	"strconv"
	"strings"

	credit "github.com/srin1k3th/k_hacks_finals/loans/core"
)

func explainBank(output narrative, trace *credit.BankTrace, language string, reasonStyle, planStyle int) narrative {
	copy := bankCopy[language]
	evidence := trace.Findings
	output.Summary = copy[evidence.Kind][reasonStyle]
	if evidence.Kind == "bank_yes" {
		return output
	}

	original := evidence.Original
	for _, failed := range evidence.Unchanged {
		output.StillNo = append(output.StillNo, describeBankChange(failed, original, copy))
	}
	if len(evidence.Successes) == 0 {
		output.Summary = fmt.Sprintf(output.Summary, len(trace.Probes))
		output.Reasons = append(output.Reasons, copy["scope"][0])
		output.Plan = append(output.Plan, copy["no_next_step"][planStyle])
		return output
	}

	best := evidence.Successes[0]
	change := describeBankChange(best, original, copy)
	output.Summary = fmt.Sprintf(output.Summary, change)

	var heldFixed []string
	if best.LoanAmount == 0 {
		heldFixed = append(heldFixed, fmt.Sprintf(copy["fixed_loan"][0], dollars(original.LoanAmount)))
	}
	heldFixed = append(heldFixed, fmt.Sprintf(copy["fixed_fico"][0], original.FICO), fmt.Sprintf(copy["fixed_income"][0], dollars(original.AnnualIncome)))
	if best.DTIPercent == nil {
		heldFixed = append(heldFixed, fmt.Sprintf(copy["fixed_dti"][0], original.DTIPercent))
	}
	if best.Term == 0 {
		heldFixed = append(heldFixed, fmt.Sprintf(copy["fixed_term"][0], original.Term))
	}
	output.Reasons = append(output.Reasons, fmt.Sprintf(copy["fixed"][0], strings.Join(heldFixed, " · ")))

	next := "next_amount"
	if best.Term > 0 {
		next = "next_term"
	} else if best.DTIPercent != nil {
		next = "next_dti"
	}
	output.Plan = append(output.Plan, copy[next][planStyle])
	for _, other := range evidence.Successes[1:] {
		if len(output.Plan) == 3 {
			break
		}
		output.Plan = append(output.Plan, fmt.Sprintf(copy["other"][0], describeBankChange(other, original, copy)))
	}
	return output
}

func describeBankChange(probe credit.BankProbe, original credit.LendingClubApplicant, copy map[string][2]string) string {
	var changes []string
	if probe.Term != 0 {
		changes = append(changes, fmt.Sprintf(copy["term"][0], original.Term, probe.Term))
	}
	if probe.LoanAmount != 0 {
		changes = append(changes, fmt.Sprintf(copy["amount"][0], dollars(original.LoanAmount), dollars(probe.LoanAmount)))
	}
	if probe.DTIPercent != nil {
		changes = append(changes, fmt.Sprintf(copy["dti"][0], original.DTIPercent, *probe.DTIPercent))
	}
	return strings.Join(changes, copy["join"][0])
}

func dollars(amount int) string {
	value := strconv.Itoa(amount)
	if len(value) <= 3 {
		return "$" + value
	}
	return "$" + value[:len(value)-3] + "," + value[len(value)-3:]
}

var bankCopy = map[string]map[string][2]string{
	"en": {
		"bank_yes":        {"The bank returned Yes for the application as entered.", "The submitted terms received Yes."},
		"single_change":   {"One change flipped the bank’s answer. %s.", "The decision changed from No to Yes with one input change. %s."},
		"combined_change": {"Two changes together flipped the bank’s answer. %s.", "The bank returned Yes when we tested these changes together. %s."},
		"no_flip":         {"All %d tested changes still returned No.", "None of the %d variations changed the decision."},
		"scope":           {"These comparisons establish what happened for the tested inputs. The bank’s internal reasons are unavailable."},
		"fixed":           {"What stayed the same: %s."},
		"fixed_loan":      {"%s requested"},
		"fixed_fico":      {"FICO %d"},
		"fixed_income":    {"%s annual income"},
		"fixed_dti":       {"%.2f%% debt-to-income"},
		"fixed_term":      {"%d-month term"},
		"term":            {"The term changed from %d to %d months"},
		"amount":          {"The requested amount changed from %s to %s"},
		"dti":             {"The debt-to-income ratio changed from %.2f%% to %.2f%%"},
		"join":            {" · "},
		"other":           {"Another tested option returned Yes. %s."},
		"next_term":       {"Compare the monthly payment for the tested term with your budget before choosing it. Ask for a quote that includes interest and fees.", "Ask for a monthly payment quote on the tested term, including interest and fees. Check that it fits your budget."},
		"next_amount":     {"Check whether the tested loan amount still covers what you need.", "If the tested amount covers what you need, compare that request."},
		"next_dti":        {"Check whether your documented debt payments could reach the tested ratio at the same income.", "Compare the tested ratio with your documented monthly debts and income before reapplying."},
		"no_next_step":    {"Review the application figures before trying a new scenario. The tests found no change to recommend.", "Check the figures entered. We have no bank-confirmed alternative for this case."},
	},
	"ta": {
		"bank_yes":        {"உள்ளிட்ட விண்ணப்பத்திற்கு மாதிரி வங்கி ஆம் என்றது.", "விண்ணப்பத்தின் விவரங்களுக்கு ஆம் என்ற பதில் கிடைத்தது."},
		"single_change":   {"ஒரு மாற்றத்தால் வங்கியின் பதில் இல்லை என்பதிலிருந்து ஆம் என மாறியது. %s.", "ஒரே விவரத்தை மாற்றியபோது வங்கி ஆம் என்றது. %s."},
		"combined_change": {"இரண்டு மாற்றங்களைச் சேர்த்துச் சோதித்தபோது வங்கி ஆம் என்றது. %s.", "இரண்டு மாற்றங்களும் உள்ள விண்ணப்பத்திற்கு ஆம் என்ற பதில் கிடைத்தது. %s."},
		"no_flip":         {"சோதித்த %d மாற்றங்களுக்கும் இல்லை என்ற பதில் கிடைத்தது.", "%d மாற்றங்களைச் சோதித்தும் முடிவு மாறவில்லை."},
		"scope":           {"சோதித்த விவரங்களுக்கு வங்கி அளித்த பதில்கள் இவை. வங்கியின் உள் காரணங்கள் கிடைக்கவில்லை."},
		"fixed":           {"மாறாத விவரங்கள்: %s."},
		"fixed_loan":      {"கோரிய தொகை %s"},
		"fixed_fico":      {"FICO %d"},
		"fixed_income":    {"ஆண்டு வருமானம் %s"},
		"fixed_dti":       {"கடன்-வருமான விகிதம் %.2f%%"},
		"fixed_term":      {"கடன் காலம் %d மாதங்கள்"},
		"term":            {"கடன் காலம் %d மாதங்களிலிருந்து %d மாதங்களாக மாறியது"},
		"amount":          {"கோரிய தொகை %s இலிருந்து %s ஆக மாறியது"},
		"dti":             {"கடன்-வருமான விகிதம் %.2f%% இலிருந்து %.2f%% ஆக மாறியது"},
		"join":            {" · "},
		"other":           {"மற்றொரு சோதனைக்கும் ஆம் என்ற பதில் கிடைத்தது. %s."},
		"next_term":       {"சோதித்த கடன் காலத்துக்கான வட்டி மற்றும் கட்டணங்கள் உள்ளிட்ட மாதத் தவணையைக் கேட்டுப் பெறுங்கள். அது உங்கள் செலவுத் திட்டத்துக்குள் உள்ளதா எனப் பாருங்கள்.", "வட்டி மற்றும் கட்டணங்களுடன் மாதத் தவணை எவ்வளவு என்று கேட்டுப் பெறுங்கள். அதை உங்கள் செலவுத் திட்டத்துடன் ஒப்பிடுங்கள்."},
		"next_amount":     {"சோதித்த கடன் தொகை உங்கள் தேவைக்குப் போதுமா என்று பாருங்கள்.", "சோதித்த தொகை போதுமானால் அந்தக் கோரிக்கையை ஒப்பிடுங்கள்."},
		"next_dti":        {"அதே வருமானத்தில் சோதித்த விகிதத்தை அடைய முடியுமா என்பதை கடன் பதிவுகளுடன் ஒப்பிடுங்கள்.", "மீண்டும் விண்ணப்பிக்கும் முன் சோதித்த விகிதத்தை உங்கள் வருமானம் மற்றும் கடன் பதிவுகளுடன் ஒப்பிடுங்கள்."},
		"no_next_step":    {"புதிய மாற்றத்தைச் சோதிக்கும் முன் விண்ணப்ப விவரங்களைச் சரிபாருங்கள். ஆம் என்ற பதிலைத் தரும் மாற்றம் கிடைக்கவில்லை.", "உள்ளிட்ட விவரங்களைப் பாருங்கள். வங்கி ஆம் என்று பதிலளித்த மாற்றம் எதுவும் கிடைக்கவில்லை."},
	},
}
