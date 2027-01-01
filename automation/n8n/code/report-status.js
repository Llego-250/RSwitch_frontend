const run = $input.first().json;
const state = $getWorkflowStaticData("global");
const attempt = state.attempts?.[run.id] ?? 0;
const ready = run.status === "Completed";
state.attempts = ready || run.status === "Failed" ? {} : { [run.id]: attempt + 1 };
if (run.status === "Failed") throw new Error(`The weekly report failed: ${run.error}`);
if (!ready && attempt >= 30) throw new Error("The weekly report took too long");
return [{ json: { id: run.id, filename: run.filename, ready } }];
