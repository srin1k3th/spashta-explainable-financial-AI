// Build controls from the same source-record schema that validates the request.
function recordEditor(root, schema, value, changed) {
  root.replaceChildren();
  const displayName = (k) =>
    ({
      emi: "Monthly instalment",
      dpd_bucket_12m: "Worst payment delay in 12 months",
      foir_after_loan: "Instalments / income",
      fico_score: "FICO score",
      dti_percent: "Debt-to-income (%)",
      loan_amount_usd: "Requested amount (USD)",
      annual_income_usd: "Annual income (USD)",
      synthetic_applicant: "Synthetic test record",
    })[k] || k.replaceAll("_", " ").replace(/^./, (c) => c.toUpperCase());
  function spec(raw) {
    if (raw.$ref) return schema.$defs[raw.$ref.split("/").pop()];
    if (raw.anyOf) return spec(raw.anyOf.find((x) => x.type !== "null"));
    return raw;
  }
  function initial(raw) {
    const s = spec(raw);
    if (raw.default === null) return null;
    if (s.enum) return s.enum[0];
    if (s.type === "object")
      return Object.fromEntries(
        Object.entries(s.properties).map(([k, v]) => [k, initial(v)]),
      );
    if (s.type === "array") return [];
    if (s.format === "date") return value.as_of || "2026-12-01";
    if (s.pattern?.includes("0[1-9]"))
      return (value.as_of || "2026-12-01").slice(0, 7);
    if (s.type === "boolean") return true;
    if (s.type === "integer" || s.type === "number") return s.minimum ?? 0;
    return "";
  }
  function control(parent, raw, obj, key, title, path) {
    const s = spec(raw),
      val = obj[key];
    if (s.type === "array" || s.type === "object") {
      const group = document.createElement("details"),
        heading = document.createElement("summary");
      group.dataset.field = path;
      group.open = path === "application";
      group.append(heading);
      parent.append(group);
      if (s.type === "object") {
        heading.textContent = title;
        for (const [k, v] of Object.entries(s.properties))
          control(group, v, val, k, displayName(k), path + "." + k);
      } else {
        const list = document.createElement("div"),
          add = document.createElement("button");
        add.textContent = "Add row";
        group.append(list, add);
        function rows() {
          heading.textContent = title + " (" + val.length + ")";
          list.replaceChildren();
          val.forEach((_, i) => {
            const row = document.createElement("div");
            list.append(row);
            control(row, s.items, val, i, "Row " + (i + 1), path + "." + i);
            const del = document.createElement("button");
            del.textContent = "Remove row " + (i + 1);
            del.onclick = () => {
              val.splice(i, 1);
              rows();
              changed();
            };
            row.append(del);
          });
        }
        add.onclick = () => {
          val.push(initial(s.items));
          rows();
          changed();
        };
        rows();
      }
      return;
    }
    const wrap = document.createElement("label"),
      caption = document.createElement("span");
    caption.textContent = title;
    let input;
    const options =
      s.enum || (key === "dpd_bucket_12m" ? [0, 1, 2, 3, 4] : null);
    if (options || s.type === "boolean") {
      input = document.createElement("select");
      for (const item of options ?? [true, false]) {
        const text =
          key === "dpd_bucket_12m"
            ? ["On time", "1–30 days", "31–60 days", "61–90 days", "90+ days"][
                item
              ]
            : String(item).replaceAll("_", " ");
        input.add(new Option(text, String(item)));
      }
    } else {
      input = document.createElement("input");
      input.type =
        s.format === "date"
          ? "date"
          : s.pattern?.includes("0[1-9]")
            ? "month"
            : ["integer", "number"].includes(s.type)
              ? "number"
              : "text";
      if (input.type === "number")
        input.step = s.type === "integer" ? "1" : "any";
      if (s.minimum != null) input.min = s.minimum;
      if (s.maximum != null) input.max = s.maximum;
      if (s.maxLength) input.maxLength = s.maxLength;
    }
    input.value = val ?? "";
    input.dataset.field = path;
    if (s.const !== undefined) {
      input.value = String(s.const);
      input.disabled = true;
    }
    input.oninput = () => {
      const x = input.value;
      obj[key] =
        x === "" && raw.anyOf
          ? null
          : s.type === "boolean"
            ? x === "true"
            : x !== "" && ["number", "integer"].includes(s.type)
              ? Number(x)
              : x;
      changed();
    };
    wrap.append(caption, input);
    parent.append(wrap);
  }
  for (const key of Object.keys(schema.properties).sort(
    (a, b) => Number(b === "application") - Number(a === "application"),
  )) {
    control(root, schema.properties[key], value, key, displayName(key), key);
  }
}
