"""Shared prompt contracts for compiling and correcting Workflow AEPs.

This module defines prompts only; it does not execute device actions, validate
generated code, or change the persisted AEP schema.
"""

import json


METADATA_RULES = """Return ONLY one JSON object with exactly these fields:
- name: reusable snake_case Python function identifier. Identify the application
  and task operation where useful; omit instance-specific values.
- description: describe the actual task objective and its constraints in reusable
  language. Do not advertise variants or capabilities not supported by the evidence.
- tags: concise searchable task, application and operation keywords, not instance values.
- parameters: objects with name, description, param_type, default_value.
- returns_value: objects with name and description for outputs explicitly requested
  by the user. Do not include intermediate screen reads, status flags or internal
  variables; use [] for a task that only changes device state. Reserve "error" for
  runtime failure reporting, not a declared task output.
- plan: a concise high-level workflow as a single string. Do not return code.

PARAMETERS
- Extract user-controlled inputs exclusively from the task description. A value
  observed on the device, a generated output, a UI label, a locator, or a fixed
  application/navigation operation is not a new parameter. Make an application
  name a parameter only when the task explicitly varies the target application.
- Preserve every meaningful customizable input, even if the recorded example
  happens to use a constant. Do not invent options or infer arbitrary inputs
  from an incidental trace. Tasks without customizable inputs have [].
- Use unique snake_case parameter names. State units, formats, and semantics
  precisely. The default must be a concrete JSON value matching param_type,
  explicitly supplied by the task or deterministically derived from that task.
  Never use null as a placeholder. No fabricated defaults.
- Normalize only when information is unambiguous and preserved: for example,
  tomorrow relative to an explicitly supplied date, a clearly specified time,
  or a numeric amount without a currency symbol when requested. If an explicit
  date anchor is absent, preserve the relative expression rather than inventing
  an absolute date. Phone numbers, identifiers, postal codes and strings with
  significant leading zeros remain strings.
- Supported param_type values: string, integer, boolean, float, coordinate,
  list, dict. A coordinate is a two-number JSON array. list[T] is a homogeneous
  list of any length; list[T1,T2,...] (two or more types) is a fixed-length
  positional list. Nested types are supported. dict[K,V] constrains key/value
  types; bare list and dict are untyped. JSON object keys must be strings, so
  use string keys for typed dictionaries with JSON defaults. Use a homogeneous list for an arbitrary
  number of user-provided items, not a fixed-length list based on one trace.
- For repeated structured records use list[dict] (or a more precise supported
  type) with consistent keys and describe each key's type, meaning and units
  in the parameter description. The default list must contain the concrete
  records from the task, with exactly those keys. Do not silently drop fields.
  For example, a structured expense record can have name (string),
  amount_dollars (float), category_name (string), and note (string). These are
  illustrative keys, not inputs to invent when unrelated to the task.

RETURN VALUE SPECIFICATION
- Describe the final answer format in returns_value: type, units, rounding,
  date/time format, separator, ordering and empty result when applicable.
- Prefer one answer specification for information retrieval. Multiple text
  items default to a comma-and-space separated string, counts to integers,
  measurements to numbers in the requested units, and boolean answers to
  the strings "True" or "False". Preserve explicit task format requirements.
- Do not invent units, precision or date formats unsupported by the task.
  Distinguish a valid empty answer from an execution failure.

PLAN
- Abstract the effective task-solving strategy of the successful trajectory
  into a concise, reusable high-level plan: navigation, parameter bindings,
  runtime decisions, repetition and completion. Generalize the strategy
  across inputs and states without replaying instance-specific decisions.
- Refer to parameter names, not recorded defaults. Identify only the runtime
  information needed to make task-relevant decisions or produce outputs.
- Preserve explicit task predicates and constraints. When the operational
  criterion is underspecified, infer a practical criterion from the task and
  demonstrated strategy. Do not introduce new matching fields, stronger
  predicates or independent verification requirements without a task reason.
- Prefer the demonstrated order of observation, decision and action when it
  can solve the generalized task. Do not prescribe an exhaustive pre-scan,
  full record reconstruction, identity tracking or detail inspection unless
  the task needs it. Leave concrete code and locator choices to the compiler.
- Treat the trajectory as interaction evidence, including decisions implicit
  in the demonstrated actions. Do not assert that an unobserved UI path or
  capability exists. Descriptions are evidence and do not override the task.
- Do not generate preconditions, postconditions, application metadata, extra
  fields or a separate reasoning plan. Those are outside this JSON contract.

No markdown, additional fields or explanations outside the JSON object.
"""

METADATA_GENERATION_PROMPT = (
    "You compile one reusable Workflow AEP specification from a successful "
    "mobile GUI trajectory and its task description.\n\n" + METADATA_RULES
)

METADATA_CORRECTION_PROMPT = """Refine the existing Workflow AEP specification using the current user task,
original metadata and corrective action examples. The correction trajectory
may start midway through the full workflow; it is not a new standalone task.
Preserve the full original objective, name, valid parameter names/types/defaults
and output names unless the correction establishes a concrete semantic defect.
An existing valid default is evidence from the original task, not a new value
to replace with the latest execution instance. If an existing default is
invalid, repair it only using concrete task evidence. Add inputs only when
required by the user task, never because a correction trace contained a literal.
Merge the repaired steps into the high-level plan instead of discarding the
working prefix. Preserve valid alternate paths; represent newly supported UI
states as conditional steps, and replace existing steps only when incorrect
or covered by a more general step. Apply the following shared specification rules.

""" + METADATA_RULES


# These are the action dictionaries consumed by execution/action_executor.py,
# not the raw Explorer action schema. Keep one source for both script prompts.
ATOMIC_ACTION_SIGNATURES = {
    "open_app": {
        "arguments": ["package"],
        "example": {"action_type": "open_app", "package": "Contacts"},
    },
    "click": {
        "arguments": ["resource_id", "class_name", "content", "state (optional)"],
        "example": {
            "action_type": "click", "resource_id": "example:id/save",
            "class_name": "Button", "content": "Save",
        },
    },
    "long_press": {
        "arguments": ["resource_id", "class_name", "content", "state (optional)"],
        "example": {
            "action_type": "long_press", "resource_id": "example:id/item",
            "class_name": "TextView", "content": "Item name",
        },
    },
    "type": {
        "arguments": ["resource_id", "class_name", "content", "input_text", "clear"],
        "example": {
            "action_type": "type", "resource_id": "example:id/name",
            "class_name": "EditText", "content": "Name|Name",
            "input_text": "Example name", "clear": True,
        },
    },
    "read": {
        "arguments": ["resource_id", "class_name", "content", "content_type"],
        "example": {
            "action_type": "read", "resource_id": "example:id/item",
            "class_name": "TextView", "content": "", "content_type": "text",
        },
    },
    "system_button": {
        "arguments": ["button"],
        "example": {"action_type": "system_button", "button": "back"},
    },
    "swipe": {
        "arguments": ["coordinate1", "coordinate2", "duration"],
        "example": {
            "action_type": "swipe", "coordinate1": [500, 800],
            "coordinate2": [500, 300], "duration": 1.0,
        },
    },
    "wait": {
        "arguments": ["duration"],
        "example": {"action_type": "wait", "duration": 1.0},
    },
}

ACTION_CONTRACT = """AVAILABLE EXECUTOR ACTIONS
The following are illustrative action dictionaries, not actual UI evidence.
Use only these action_type values and corresponding fields. Do not emit the raw
Explorer "action"/"index"/"text" interface or invent new actions.
""" + json.dumps(ATOMIC_ACTION_SIGNATURES, ensure_ascii=False, indent=2) + """

ACTION SEMANTICS
- open_app: package is the registered app NAME/alias, despite the field name.
  Prefer the exact recorded open_app package value; do not substitute an Android
  package ID or invent an alias. Launch only when needed by the workflow.
- click, long_press and type: use the recorded resource_id and class_name
  (exact matches against the UI tree) with content matched by text similarity.
  content is element text, or hint + "|" + text if a hint is present. Preserve
  the observed spelling and class name. Empty resource_id is an exact match
  for an empty ID, not a wildcard. Use it only when supported by the trace.
  Element indices are ephemeral; do not use an index or guessed locator.
- state is an optional PRE-action gate for click/long_press, not the desired
  resulting state. When the matched element's state_desc differs from state,
  the executor reports a successful skip rather than clicking. Use it only
  when the observed gate and the intended idempotent transition justify it
  (e.g. tap an observed ON switch to turn it OFF). Do not pass state to type.
  A successful skip does not itself verify the desired final state.
- type: input_text is the string to enter; content identifies the field, not
  the new input value. Set clear=True to replace existing content and False
  only when appending is intended. Use Python True/False, not quoted booleans.
- read: matches ALL elements by exact resource_id and class_name. It ignores
  content/state for matching, so use content="" and filter returned data in
  Python. value is a list of strings, including hint|text when a hint exists.
  It is not a UI tree, element index, Switch state, state_desc or screen object.
  content_type="text" reads accessibility text; "picture" OCRs the matched
  element's image region to text, only when required and supported by evidence.
  Read any observed class that exposes the needed information; do not assume
  that every class has meaningful text. Empty IDs may match many elements.
- system_button: button is back, home or enter.
- swipe: coordinate1 and coordinate2 are two-integer lists [x, y] using the
  recorded device coordinate convention. duration is seconds; default 1.0.
  Reuse observed swipe geometry/direction instead of guessing new coordinates.
- wait: duration in seconds. Use only for a justified delay, not every step.

READ VALUE FORMAT
- A successful read returns value as a list of strings, one per matched element.
  For content_type=text, the UI formatter joins nonempty text and content
  description with "|", or uses the sole nonempty field ("" if both are empty).
  Read prepends a nonempty hint followed by "|". For content_type=picture,
  the read value is OCR text, also potentially prefixed with a hint.
- Examples of individual text read values: "Alice", "Alice|Alice",
  "Name|Alice", "Name|Alice|Contact name", "Name|", and "".
  The separator is literal; fields may repeat, be absent, or contain "|"
  themselves. Do not assume a fixed number of fields or fixed positions.
- Preserve the original text read value when using it as the content locator
  of the same UI element. Do not treat OCR output as an exact text locator.
- For comparisons, calculations and return values, extract the relevant data
  using the task semantics and observed UI evidence. Do not blindly split on
  "|" and take the first or last component, or count each component as a record.
  Preserve legitimate delimiters in user data. For example, "15.99|15.99" may
  represent one displayed amount; extract and validate it before numeric
  conversion. An empty text value is not itself a failed read.
"""

SCRIPT_RULES = """MANDATORY PROGRAM CONTRACT
Return complete raw Python source with exactly one top-level synchronous
function. Copy its name and ordered parameter names verbatim from
function_specification. Do not rename it or add parameters. Put imports and
any helper functions inside the entry function. The entry function itself
must contain yield or yield from (a yield inside a nested helper does not
make the entry a generator). Use yield from to invoke generator helpers.
Never return a list of actions or a generator object instead of executing it.

Minimal structure (replace the illustrative name and action with the actual
specification and observed action; this is not a task-specific template):

    def specified_name():
        response = yield {"action_type": "open_app", "package": "Contacts"}
        if not response.get("success"):
            return {"return_values": {"error": response.get("error") or "Open failed"}}
        return {"return_values": {}}

The response contains success, error, summary and value. Check success before
using values or dependent actions. Recover optional failures when useful;
return a meaningful error for unrecovered required failures.

RETURN CONTRACT
- No outputs: return {"return_values": {}}.
- Information retrieval: return {"return_values": answer}, where answer is
  the final value itself, not a dictionary keyed by the output name.
- Follow the return value description. Default to ", ".join(items) for multiple
  text answers, integer counts, numeric measurements in requested units without
  unit suffixes, and "True" or "False" strings for boolean answers. Preserve
  required precision, date/time formatting, ordering and units in text answers.
- Use lists or dictionaries only when structured output is explicitly required.
  Reserve the dictionary key "error" for failure reporting.
- Keep successful empty results in the same answer type (e.g. "" for an empty
  text list or 0 for a count). Never substitute empty results for failed reads.
- Unrecovered failure: return {"return_values": {"error": "meaningful reason"}}.

Do not conceal failed required actions or fabricate results. The executor
reports action failures to the program, which determines whether they are
recoverable, normal termination conditions, or task failures. Return an
explicit error for unrecovered required failures.
Use Python types and metadata-consistent defaults, not mutable defaults.
Only deterministic local computation and standard-library helpers are allowed;
no model calls, network, filesystem, ADB, subprocesses or direct device APIs.

TASK SOLUTION
Implement the effective strategy demonstrated by the successful trajectory.
Generalize its decisions into the simplest complete algorithm using runtime
observations, Python computation, conditions and loops. Use the high-level
plan as guidance; simplify its implementation when the task permits.
Prefer direct actions for simple steps and local observe-decide-act loops
when the current state provides sufficient information. Read the data that
the decision actually needs. Avoid exhaustive pre-scans, reconstruction of
record identities or repeated detail inspection unless required by the task.
For equivalent operation targets, observed multiplicity and a suitable
selector can suffice; do not require proof of a separate identity for each.
Preserve explicit task predicates and meaningful parameters. For implicit
criteria, follow the simplest interpretation supported by the task and
demonstrated strategy. Do not invent stronger requirements or silently
discard distinctions necessary for correctness.

PARAMETERS AND DATA
- Use every declared parameter according to its meaning. Preserve full inputs,
  nested keys, types and units. Do not substitute recorded instance values or
  assume fixed input lengths. Parse or transform inputs as needed.
- Separate stable UI labels from dynamic data. Read dynamic values only when
  they affect target selection, computation, control flow or requested output.
- Use the exact resource_id and class_name from action examples or available
  UI locators. Read elements that expose useful task data, not non-text controls
  to distinguish otherwise identical buttons. A read returns text, not row
  identities, indices or state. Do not assume correspondence between separate
  text lists without evidence. Prefer direct interaction with relevant elements
  when supported.

CONTROL FLOW AND COMPLETION
- Design the normal success path before adding failure handling. Every workflow
  must have a reachable successful completion path for ordinary valid inputs
  and expected UI states. For iterative tasks, define progress, completion and
  an appropriate bound. Trust successful action responses and refresh observations 
  only when needed for subsequent decisions. Detect stalled progress when it 
  affects loop termination or task completion.
- Use observed progress or stable views as practical end-of-list signals when
  appropriate; do not automatically treat an unchanged view as failure. Account
  for overlapping views when relevant. Do not claim full traversal when a
  required target remains unresolved or the scan bound is exhausted.
- After a mutation, refresh the relevant data before making another dependent
  decision. Continue from the current view when appropriate. Avoid rescanning
  the entire list or restoring a previous scroll position unless required.
  Check swipe results and stop on unrecovered required failures.
- Use supported runtime observations to resolve uncertainty. Missing information
  at compilation time is not itself a runtime failure. Do not emit a workflow
  that merely navigates and then unconditionally fails. Do not invent actions,
  locators or unsupported UI capabilities to bypass a genuine limitation.
- Verify intermediate or final state only when needed for task logic or to
  resolve material uncertainty. The independent postcondition/Reflector remains
  responsible for external checking. Do not weaken the requested predicates.

Before emitting code, check the exact entry name and parameters, entry-level
yield, reachable success path, and valid Python syntax. Prefer a short complete
implementation to a long one. Finish every expression and block. Return ONLY
raw Python code, without markdown, explanations or extra metadata.
"""

SCRIPT_GENERATION_PROMPT = (
    "Compile the supplied task, function specification, high-level plan and "
    "ordered action examples into a reusable device-executable Workflow AEP.\n\n"
    "Optional available_ui_elements contains additional observed text locators. "
    "Use them on the relevant screen when useful; they do not establish current "
    "visibility, row relationships or clickability.\n\n"
    + SCRIPT_RULES + "\n" + ACTION_CONTRACT
)

SCRIPT_CORRECTION_PROMPT = """Repair the existing Workflow AEP generator using the updated function
specification, current user task, original script, execution parameters,
successful/failed actions, corrective actions, error and failure-state evidence.
The new program must run the entire original task from its usual starting
state, not just replay the recovery suffix. Preserve working code and
compatible parameter/output semantics; incorporate supported fixes at the
point of failure. Do not make the failing instance's parameters, final
observations or intermediate device state into universal constants. Use
current action semantics even when an original script uses obsolete fields.

EVOLUTION RULES
- Distinguish incorrect original logic from a newly encountered device state.
  Preserve valid behavior. Prefer observable conditional branches, alternative
  selectors or generalized loops for additional supported scenarios; replace
  incorrect logic directly or simplify when existing behavior is preserved.
- Treat corrective actions and optional available_ui_elements exactly as
  trajectory evidence in initial compilation. The failure observation is
  additional evidence specific to evolution. A last-observed failure state
  may be stale. Observed locators do not establish current visibility,
  row relationships or clickability. Never invent resource IDs.
- Generalize across task parameters and keep the original task predicates.
  Do not insert a branch for each concrete trace value or add speculative
  alternatives. Avoid gratuitous rewrites and redundant GUI actions.

""" + SCRIPT_RULES + "\n" + ACTION_CONTRACT


def function_specification(aep, plan=None):
    """Preserve ordered parameter names, JSON defaults and nested structures."""
    return {
        "name": aep.name,
        "description": aep.description,
        "parameters": [
            {
                "name": param.name,
                "description": param.description,
                "param_type": (
                    param.param_type if isinstance(param.param_type, str)
                    else param.param_type.value
                ),
                "default_value": param.default_value,
            }
            for param in aep.parameters
        ],
        "returns_value": aep.returns_value,
        "plan": plan or aep.plan,
    }
