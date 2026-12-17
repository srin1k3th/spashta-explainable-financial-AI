package credit

import (
	"context"
	"fmt"
	"math"
	"math/rand"
)

type labelledRow struct {
	x [5]float64
	y float64
}

// TrainSurrogate learns only from binary replies. Rows past the split never
// enter feature scaling or the optimizer.
func TrainSurrogate(ctx context.Context, query BankQuery, logf func(string)) (Surrogate, error) {
	const train, holdout = 1000, 250
	const epochs = 150
	rng := rand.New(rand.NewSource(823))
	rows := make([]labelledRow, 0, train+holdout)
	seen := map[LendingClubApplicant]bool{}
	positive := 0
	for len(rows) < cap(rows) {
		a := LendingClubApplicant{FICO: 660 + rng.Intn(161), AnnualIncome: 20000 + 1000*rng.Intn(131), DTIPercent: float64(rng.Intn(5001)) / 100, LoanAmount: 1000 + 250*rng.Intn(157), Term: 36 + 24*rng.Intn(2)}
		if seen[a] {
			continue
		}
		seen[a] = true
		reply, err := query(ctx, a)
		if err != nil {
			return Surrogate{}, fmt.Errorf("query %d: %w", len(rows)+1, err)
		}
		row := labelledRow{x: a.Features()}
		switch reply {
		case "yes":
			row.y = 1
			positive++
		case "no":
		default:
			return Surrogate{}, fmt.Errorf("unexpected bank reply")
		}
		rows = append(rows, row)
		if len(rows)%125 == 0 {
			logf(fmt.Sprintf("Bank queries %d/1250 · %d yes, %d no", len(rows), positive, len(rows)-positive))
		}
	}
	m := Surrogate{Kind: "binary_bank_surrogate_v1", TrainRows: train, HoldoutRows: holdout}
	labels := 0
	for _, row := range rows[:train] {
		labels += int(row.y)
		for j, x := range row.x {
			m.Center[j] += x / train
		}
	}
	if labels == 0 || labels == train {
		return Surrogate{}, fmt.Errorf("training split needs both bank outcomes")
	}
	for _, row := range rows[:train] {
		for j, x := range row.x {
			d := x - m.Center[j]
			m.Scale[j] += d * d / train
		}
	}
	for j := range m.Scale {
		m.Scale[j] = math.Sqrt(m.Scale[j])
	}
	for i := range rows {
		for j := range rows[i].x {
			rows[i].x[j] = (rows[i].x[j] - m.Center[j]) / m.Scale[j]
		}
	}
	predict := func(row labelledRow) float64 {
		z := m.Weights[0]
		for j, x := range row.x {
			z += x * m.Weights[j+1]
		}
		return 1 / (1 + math.Exp(-z))
	}
	logf("Fitting logistic surrogate on 1,000 labelled applications. Reserved 250 for evaluation.")
	for epoch := 1; epoch <= epochs; epoch++ {
		if err := ctx.Err(); err != nil {
			return Surrogate{}, err
		}
		var gradient [6]float64
		loss := 0.0
		for _, row := range rows[:train] {
			p := predict(row)
			d := p - row.y
			loss -= row.y*math.Log(p) + (1-row.y)*math.Log1p(-p)
			gradient[0] += d
			for j, x := range row.x {
				gradient[j+1] += x * d
			}
		}
		for j, g := range gradient {
			g /= train
			if j > 0 {
				g += 0.002 * m.Weights[j]
			}
			m.Weights[j] -= 0.45 * g
		}
		if epoch == 1 || epoch%25 == 0 {
			logf(fmt.Sprintf("Epoch %3d/150 · training log loss %.5f", epoch, loss/train))
		}
	}
	for _, row := range rows[train:] {
		if (predict(row) >= 0.5) == (row.y == 1) {
			m.HoldoutMatches++
		}
		m.HoldoutBankYes += int(row.y)
	}
	logf(fmt.Sprintf("Held-out agreement %d/%d (%.1f%%)", m.HoldoutMatches, holdout, 100*float64(m.HoldoutMatches)/holdout))
	return m, nil
}
