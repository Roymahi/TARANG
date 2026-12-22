// Keep customer-facing statements tied to the same daily stock calculation.
export function stockStory(result, duration) {
  const firstMissedDay = result.days.find(day => day.shortfall > 0)?.day;
  const title = firstMissedDay
    ? `You could miss sales from day ${firstMissedDay}.`
    : `Your stock can cover all ${duration} days.`;
  return { firstMissedDay, title, covered: !firstMissedDay };
}
export function planSteps(plan, input) {
  const transfer = Math.min(plan.transfer, input.reserve);
  const steps = [];
  if (transfer) steps.push(`Bring ${transfer.toLocaleString('en-IN')} items from your other location on day 1.`);
  if (plan.quantity) {
    const source = plan.id === 'express' ? 'an express delivery' : plan.id === 'secondary' ? 'Supplier C' : 'Supplier D';
    steps.push(`Get ${plan.quantity} items from ${source} on day ${plan.arrival}.`);
  }
  if (!steps.length) steps.push(`Use your current stock and wait for regular deliveries after day ${input.duration}.`);
  return steps;
}
