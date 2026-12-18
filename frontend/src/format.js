export function formatPkr(amount) {
  const value = Number(amount);
  if (!Number.isFinite(value)) {
    return "PKR 0";
  }
  return `PKR ${value.toLocaleString("en-US")}`;
}
