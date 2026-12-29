export function formatStatusLabel(status) {
  if (status === "eligible") return "Eligible";
  if (status === "partially_eligible") return "Partially Eligible";
  if (status === "not_eligible") return "Not Eligible";
  if (status === "needs_review") return "Needs Review";
  if (status === "published") return "Published";
  return status || "Unknown";
}

export function formatDeadline(dateStr, daysRemaining) {
  if (!dateStr) return "Not specified";
  const d = new Date(`${dateStr}T00:00:00`);
  const formatted = Number.isNaN(d.getTime())
    ? dateStr
    : d.toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" });
  if (daysRemaining === null || daysRemaining === undefined) return formatted;
  if (daysRemaining < 0) return `${formatted} (Closed)`;
  if (daysRemaining === 0) return `${formatted} (Closes today)`;
  return `${formatted} (${daysRemaining}d left)`;
}

export function formatCriterionValue(field, val) {
  if (val === null || val === undefined || val === "") return "Not provided";
  if (field === "annual_family_income" && typeof val === "number") {
    return `₹${Math.round(val).toLocaleString("en-IN")}`;
  }
  if (field === "marks_percentage" && typeof val === "number") {
    return `${val}%`;
  }
  if (typeof val === "boolean") return val ? "Yes" : "No";
  if (Array.isArray(val)) return val.join(", ");
  return String(val);
}

export function formatOutcomeLabel(outcome) {
  if (outcome === "pass") return "✓ Pass";
  if (outcome === "fail") return "✕ Fail";
  if (outcome === "soft_miss") return "! Preference";
  return "? Check";
}

export function outcomeClass(outcome) {
  if (outcome === "pass") return "eligible";
  if (outcome === "fail") return "not_eligible";
  return "partially_eligible";
}

export function formatProviderType(pt) {
  const map = {
    govt_central: "Central Govt",
    govt_state: "State Govt",
    government: "Government",
    private: "Private",
    ngo: "NGO",
    university: "University",
  };
  return map[pt] || pt || "Other";
}
