const state = $getWorkflowStaticData("global");
const { id } = $("Verify signature").first().json;
state.seen = [...(state.seen ?? []), id].slice(-500);
return [{ json: { id } }];
