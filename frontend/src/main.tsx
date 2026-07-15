import { type CSSProperties, StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  ArrowDown,
  ArrowUp,
  Calculator,
  CircleAlert,
  CirclePlus,
  ClipboardList,
  LoaderCircle,
  Minus,
  Scale,
  Sparkles,
  Trash2,
  WandSparkles,
} from "lucide-react";
import "./styles.css";

type Direction = "higher_is_better" | "lower_is_better";

type Criterion = {
  key: string;
  name: string;
  weight: number;
  direction: Direction;
};

type Option = {
  id: string;
  name: string;
  description?: string;
  scores: Record<string, number>;
};

type Template = {
  key: string;
  name: string;
  description: string;
  criteria: Criterion[];
};

type EvaluationResult = {
  question: string;
  winner: OptionResult;
  confidence: number;
  verdict: string;
  rankings: OptionResult[];
  warnings: string[];
};

type DraftResult = {
  question: string;
  options: Array<{
    name: string;
    scores: Record<string, number>;
  }>;
  criteria: Criterion[];
  committee_notes: string[];
  source: "ollama" | "emergency_committee" | string;
  fallback_reason: string | null;
};

type OptionResult = {
  name: string;
  score: number;
  rank: number;
  breakdown: Array<{
    key: string;
    name: string;
    raw_score: number;
    effective_score: number;
    weighted_score: number;
  }>;
};

type RequestState =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "success"; data: EvaluationResult }
  | { status: "error"; message: string };

type DraftState =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "success"; data: DraftResult }
  | { status: "error"; message: string };

const starterCriteria: Criterion[] = [
  { key: "actual_value", name: "Actual value", weight: 5, direction: "higher_is_better" },
  { key: "effort_required", name: "Effort required", weight: 4, direction: "lower_is_better" },
  { key: "regret", name: "Future regret", weight: 3, direction: "lower_is_better" },
];

const starterOptions: Option[] = [
  {
    id: crypto.randomUUID(),
    name: "Do the thing",
    scores: { actual_value: 6, effort_required: 8, regret: 7 },
  },
  {
    id: crypto.randomUUID(),
    name: "Absolutely do not",
    scores: { actual_value: 7, effort_required: 1, regret: 2 },
  },
];

const ridiculousQuestions = [
  "Should I rebuild my portfolio again or experience the outside world?",
  "Which biscuit deserves the extremely brief honour of being selected?",
  "Should I refactor this code or pretend the TODO is decorative?",
  "Am I tired, or am I simply in a committed relationship with avoidance?",
  "Should I start a side project with no business model and excellent vibes?",
];

const emptyStateLines = [
  "Set the stakes, score the options, and ask the machine to be theatrically certain.",
  "No verdict yet. The committee is still arranging its tiny nameplates.",
  "Feed it a low-stakes dilemma and it will return with office stationery.",
];

const loadingLines = [
  "Consulting the paperwork...",
  "Weighing consequences no one asked us to quantify...",
  "Assembling a committee with strong opinions and no qualifications...",
  "Cross-referencing vibes with imaginary governance policy...",
];

function App() {
  const [question, setQuestion] = useState("Should I rebuild my portfolio again?");
  const [criteria, setCriteria] = useState<Criterion[]>(starterCriteria);
  const [options, setOptions] = useState<Option[]>(starterOptions);
  const [templates, setTemplates] = useState<Template[]>([]);
  const [requestState, setRequestState] = useState<RequestState>({ status: "idle" });
  const [draftState, setDraftState] = useState<DraftState>({ status: "idle" });
  const [loadingLine, setLoadingLine] = useState(loadingLines[0]);
  const [emptyLine, setEmptyLine] = useState(emptyStateLines[0]);
  const scoreGridStyle = {
    gridTemplateColumns: `minmax(170px, 1.1fr) repeat(${criteria.length}, minmax(130px, 1fr)) 52px`,
  } satisfies CSSProperties;

  async function loadTemplates() {
    try {
      const response = await fetch("/api/v1/templates");
      if (!response.ok) return;
      setTemplates(await response.json());
    } catch {
      setTemplates([]);
    }
  }

  useEffect(() => {
    void loadTemplates();
  }, []);

  function applyTemplate(template: Template) {
    const nextScores = Object.fromEntries(template.criteria.map((criterion) => [criterion.key, 5]));
    setCriteria(template.criteria);
    setOptions((current) =>
      current.map((option) => ({
        ...option,
        scores: nextScores,
      })),
    );
    setRequestState({ status: "idle" });
    setDraftState({ status: "idle" });
  }

  function addOption() {
    const scores = Object.fromEntries(criteria.map((criterion) => [criterion.key, 5]));
    setOptions((current) => [
      ...current,
      { id: crypto.randomUUID(), name: `Option ${current.length + 1}`, scores },
    ]);
  }

  function randomizeQuestion() {
    setQuestion((current) => pickNext(current, ridiculousQuestions));
    setRequestState({ status: "idle" });
    setDraftState({ status: "idle" });
    setEmptyLine((current) => pickNext(current, emptyStateLines));
  }

  function removeOption(optionId: string) {
    setOptions((current) => current.filter((option) => option.id !== optionId));
  }

  function updateOptionName(optionId: string, name: string) {
    setOptions((current) =>
      current.map((option) => (option.id === optionId ? { ...option, name } : option)),
    );
  }

  function updateScore(optionId: string, criterionKey: string, value: number) {
    setOptions((current) =>
      current.map((option) =>
        option.id === optionId
          ? { ...option, scores: { ...option.scores, [criterionKey]: value } }
          : option,
      ),
    );
  }

  function addCriterion() {
    const key = `criterion_${criteria.length + 1}`;
    const criterion: Criterion = {
      key,
      name: `Criterion ${criteria.length + 1}`,
      weight: 3,
      direction: "higher_is_better",
    };
    setCriteria((current) => [...current, criterion]);
    setOptions((current) =>
      current.map((option) => ({ ...option, scores: { ...option.scores, [key]: 5 } })),
    );
  }

  function removeCriterion(key: string) {
    setCriteria((current) => current.filter((criterion) => criterion.key !== key));
    setOptions((current) =>
      current.map((option) => {
        const { [key]: _removed, ...scores } = option.scores;
        return { ...option, scores };
      }),
    );
  }

  function updateCriterion(index: number, updates: Partial<Criterion>) {
    setCriteria((current) =>
      current.map((criterion, currentIndex) =>
        currentIndex === index ? { ...criterion, ...updates } : criterion,
      ),
    );
  }

  async function evaluate() {
    setRequestState({ status: "loading" });
    setLoadingLine((current) => pickNext(current, loadingLines));

    try {
      const response = await fetch("/api/v1/decisions/evaluate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question,
          criteria,
          options: options.map(({ name, scores }) => ({ name, scores })),
        }),
      });

      if (!response.ok) {
        const body = await response.json();
        throw new Error(readApiError(body));
      }

      setRequestState({ status: "success", data: await response.json() });
    } catch (error) {
      setRequestState({
        status: "error",
        message: error instanceof Error ? error.message : "The committee lost the paperwork.",
      });
    }
  }

  async function draftFromQuestion() {
    setDraftState({ status: "loading" });
    setRequestState({ status: "idle" });

    try {
      const response = await fetch("/api/v1/decisions/draft", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });

      if (!response.ok) {
        const body = await response.json();
        throw new Error(readApiError(body));
      }

      const draft = (await response.json()) as DraftResult;
      setQuestion(draft.question);
      setCriteria(draft.criteria);
      setOptions(
        draft.options.map((option) => ({
          id: crypto.randomUUID(),
          name: option.name,
          scores: option.scores,
        })),
      );
      setDraftState({ status: "success", data: draft });
      setEmptyLine("The committee has invented paperwork. You may now amend the nonsense.");
    } catch (error) {
      setDraftState({
        status: "error",
        message:
          error instanceof Error
            ? error.message
            : "The committee tried to invent paperwork and got trapped in a cupboard.",
      });
    }
  }

  const canRemoveOption = options.length > 2;
  const canRemoveCriterion = criteria.length > 1;

  return (
    <main className="app-shell">
      <section className="masthead" aria-labelledby="page-title">
        <div>
          <p className="eyebrow">Office of Disproportionate Analysis</p>
          <h1 id="page-title">A tiny tribunal for unserious decisions.</h1>
          <p className="masthead-copy">
            Feed it a trivial choice. Receive a verdict with the confidence of a man holding
            a clipboard near a printer.
          </p>
        </div>
        <div className="status-pill" aria-label="Backend status">
          <Scale size={18} />
          FastAPI-backed
        </div>
      </section>

      <section className="workspace" aria-label="Decision workbench">
        <div className="left-rail">
          <section className="panel question-panel">
            <div className="panel-heading">
              <ClipboardList size={20} />
              <h2>Case File</h2>
            </div>
            <button className="question-shuffle" type="button" onClick={randomizeQuestion}>
              <WandSparkles size={17} />
              Generate a worse question
            </button>
            <button
              className="ai-draft-button"
              type="button"
              onClick={draftFromQuestion}
              disabled={draftState.status === "loading"}
            >
              {draftState.status === "loading" ? (
                <LoaderCircle className="spin" size={17} />
              ) : (
                <Sparkles size={17} />
              )}
              Let the committee invent the paperwork
            </button>
            <label className="field">
              <span>Matter requiring needless escalation</span>
              <textarea value={question} onChange={(event) => setQuestion(event.target.value)} />
            </label>
            <DraftNotes state={draftState} />
          </section>

          <section className="panel">
            <div className="panel-heading">
              <Sparkles size={20} />
              <h2>Templates</h2>
            </div>
            <div className="template-grid">
              {templates.map((template) => (
                <button
                  className="template-button"
                  key={template.key}
                  type="button"
                  onClick={() => applyTemplate(template)}
                >
                  <strong>{template.name}</strong>
                  <span>{template.description}</span>
                </button>
              ))}
            </div>
          </section>

          <section className="panel">
            <div className="panel-heading with-action">
              <div>
                <div className="panel-heading">
                  <Calculator size={20} />
                  <h2>Criteria</h2>
                </div>
              </div>
              <button className="icon-button" type="button" onClick={addCriterion} title="Add criterion">
                <CirclePlus size={18} />
              </button>
            </div>
            <div className="criteria-list">
              {criteria.map((criterion, index) => (
                <article className="criterion-row" key={`${criterion.key}-${index}`}>
                  <label className="field compact">
                    <span>Name</span>
                    <input
                      value={criterion.name}
                      onChange={(event) => updateCriterion(index, { name: event.target.value })}
                    />
                  </label>
                  <label className="field compact weight-field">
                    <span>Importance</span>
                    <input
                      min="1"
                      max="10"
                      type="number"
                      value={criterion.weight}
                      onChange={(event) => updateCriterion(index, { weight: Number(event.target.value) })}
                    />
                  </label>
                  <label className="field compact">
                    <span>Direction</span>
                    <select
                      value={criterion.direction}
                      onChange={(event) =>
                        updateCriterion(index, { direction: event.target.value as Direction })
                      }
                    >
                      <option value="higher_is_better">Higher wins</option>
                      <option value="lower_is_better">Lower wins</option>
                    </select>
                  </label>
                  <button
                    className="icon-button subdued"
                    type="button"
                    onClick={() => removeCriterion(criterion.key)}
                    title="Remove criterion"
                    disabled={!canRemoveCriterion}
                  >
                    <Trash2 size={17} />
                  </button>
                </article>
              ))}
            </div>
          </section>
        </div>

        <div className="main-stage">
          <section className="panel options-panel">
            <div className="panel-heading with-action">
              <div className="panel-heading">
                <Scale size={20} />
                <h2>Suspects</h2>
              </div>
              <button className="text-button" type="button" onClick={addOption}>
                <CirclePlus size={18} />
                Add suspect
              </button>
            </div>

            <div className="score-board">
              <div className="score-header" style={scoreGridStyle}>
                <span>Suspect</span>
                {criteria.map((criterion) => (
                  <span key={criterion.key}>{criterion.name}</span>
                ))}
                <span aria-hidden="true" />
              </div>
              {options.map((option) => (
                <div className="score-row" key={option.id} style={scoreGridStyle}>
                  <input
                    className="option-name"
                    value={option.name}
                    onChange={(event) => updateOptionName(option.id, event.target.value)}
                    aria-label="Option name"
                  />
                  {criteria.map((criterion) => (
                    <label className="score-input" key={criterion.key}>
                      <span className="score-direction">
                        {criterion.direction === "higher_is_better" ? (
                          <ArrowUp size={14} />
                        ) : (
                          <ArrowDown size={14} />
                        )}
                      </span>
                      <input
                        type="number"
                        min="0"
                        max="10"
                        value={option.scores[criterion.key] ?? 0}
                        onChange={(event) =>
                          updateScore(option.id, criterion.key, Number(event.target.value))
                        }
                      />
                    </label>
                  ))}
                  <button
                    className="icon-button subdued"
                    type="button"
                    onClick={() => removeOption(option.id)}
                    title="Remove option"
                    disabled={!canRemoveOption}
                  >
                    <Minus size={17} />
                  </button>
                </div>
              ))}
            </div>

            <button className="evaluate-button" type="button" onClick={evaluate}>
              {requestState.status === "loading" ? (
                <LoaderCircle className="spin" size={19} />
              ) : (
                <Calculator size={19} />
              )}
              Convene the Decision Engine
            </button>
          </section>

          <ResultPanel emptyLine={emptyLine} loadingLine={loadingLine} state={requestState} />
        </div>
      </section>
    </main>
  );
}

function DraftNotes({ state }: { state: DraftState }) {
  if (state.status === "idle") {
    return null;
  }

  if (state.status === "loading") {
    return (
      <div className="committee-notes" aria-live="polite">
        <strong>Committee status</strong>
        <p>Inventing criteria with dangerous confidence...</p>
      </div>
    );
  }

  if (state.status === "error") {
    return (
      <div className="committee-notes is-error-note" aria-live="polite">
        <strong>Committee status</strong>
        <p>{state.message}</p>
      </div>
    );
  }

  return (
    <div className="committee-notes" aria-live="polite">
      <strong>
        Draft source:{" "}
        {state.data.source === "ollama" ? "local AI" : "emergency committee fallback"}
      </strong>
      {state.data.fallback_reason ? (
        <p className="fallback-reason">Why: {state.data.fallback_reason}</p>
      ) : null}
      {state.data.committee_notes.map((note) => (
        <p key={note}>{note}</p>
      ))}
    </div>
  );
}

function ResultPanel({
  emptyLine,
  loadingLine,
  state,
}: {
  emptyLine: string;
  loadingLine: string;
  state: RequestState;
}) {
  if (state.status === "loading") {
    return (
      <section className="result-panel panel is-loading" aria-live="polite">
        <LoaderCircle className="spin" size={26} />
        <h2>{loadingLine}</h2>
        <p className="verdict-copy">This usually takes less time than deciding where to eat.</p>
      </section>
    );
  }

  if (state.status === "error") {
    return (
      <section className="result-panel panel is-error" aria-live="polite">
        <CircleAlert size={26} />
        <h2>Rejected on procedural grounds</h2>
        <p>{state.message}</p>
      </section>
    );
  }

  if (state.status !== "success") {
    return (
      <section className="result-panel panel empty-state" aria-live="polite">
        <Scale size={28} />
        <h2>No ruling yet</h2>
        <p>{emptyLine}</p>
      </section>
    );
  }

  const absurdityScore = calculateAbsurdityScore(state.data);

  return (
    <section className="result-panel panel" aria-live="polite">
      <p className="eyebrow">Official Verdict, Somehow</p>
      <h2>{state.data.winner.name}</h2>
      <p className="verdict-copy">{state.data.verdict}</p>
      <div className="stamp-row" aria-label="Decision metadata">
        <span>Filed under: avoidable certainty</span>
        <span>Absurdity index: {absurdityScore}%</span>
      </div>
      <div className="confidence-meter">
        <div>
          <span>Confidence, regrettably</span>
          <strong>{Math.round(state.data.confidence * 100)}%</strong>
        </div>
        <meter min="0" max="1" value={state.data.confidence} />
      </div>
      <div className="ranking-list">
        {state.data.rankings.map((ranking) => (
          <article className="ranking-row" key={ranking.name}>
            <span>{ranking.rank}</span>
            <strong>{ranking.name}</strong>
            <em>{ranking.score.toFixed(2)}</em>
          </article>
        ))}
      </div>
      {state.data.warnings.length > 0 && (
        <div className="warnings">
          {state.data.warnings.map((warning) => (
            <p key={warning}>
              <CircleAlert size={16} />
              {warning}
            </p>
          ))}
        </div>
      )}
    </section>
  );
}

function calculateAbsurdityScore(result: EvaluationResult) {
  const questionLength = Math.min(result.question.length, 140);
  const rankingDrama = result.rankings.length * 7;
  const confidenceDrama = Math.round(result.confidence * 23);
  return Math.min(99, 12 + (questionLength % 47) + rankingDrama + confidenceDrama);
}

function pickNext(current: string, options: string[]) {
  const currentIndex = options.indexOf(current);
  if (currentIndex === -1) {
    return options[0];
  }
  return options[(currentIndex + 1) % options.length];
}

function readApiError(body: unknown): string {
  if (
    typeof body === "object" &&
    body !== null &&
    "detail" in body &&
    Array.isArray((body as { detail?: unknown }).detail)
  ) {
    return "Some scores are missing or outside the sacred 0-10 corridor.";
  }
  return "The backend declined to dignify that request.";
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
