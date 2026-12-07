import ReactFlow, {
  Background, Controls, Handle, MarkerType, Position,
  type Edge, type Node, type NodeProps,
} from "reactflow";
import "reactflow/dist/style.css";
import { POLICY, TECH, fmt } from "../components";
import type { ResolvedStep } from "../scenario";
import type { StepModel } from "../types";

interface NodeData { step: StepModel; after?: ResolvedStep; flagged: boolean }

const NODE_W = 300;
const PITCH_Y = 150;
const GAP_X = 40;

function Val({ before, after, changed }: { before: number; after: number; changed: boolean }) {
  return changed
    ? <><s className="was">{fmt(before)}</s> → <b>{fmt(after)}</b></>
    : <>{fmt(before)}</>;
}

function StepNode({ data }: NodeProps<NodeData>) {
  const { step, after, flagged } = data;
  const changed = !!after?.touched;
  const tech = after && after.technology !== "none" ? TECH[after.technology] ?? after.technology : null;
  return (
    <div className={`fnode${changed ? " changed" : ""}${flagged ? " flagged" : ""}`}>
      <Handle type="target" position={Position.Top} isConnectable={false} />
      <div className="row between fnode-head">
        <span><b>{step.step_id}</b> · {step.role}</span>
        {tech && <span className="tag">{tech}</span>}
      </div>
      <div className="fnode-name">{step.name}</div>
      <div className="fnode-nums">
        <span>Работа: <Val before={step.processing_min} after={after?.processing ?? step.processing_min} changed={!!after?.processingChanged} /> мин</span>
        <span>Ожидание: <Val before={step.waiting_min} after={after?.waiting ?? step.waiting_min} changed={!!after?.waitingChanged} /> мин</span>
      </div>
      {step.automation_policy !== "allow" && <div className="muted fnode-policy">{POLICY[step.automation_policy]}</div>}
      <Handle type="source" position={Position.Bottom} isConnectable={false} />
    </div>
  );
}

const nodeTypes = { step: StepNode };

/** Слои по самому длинному пути от входа; устойчиво к циклам. */
function layers(steps: StepModel[]): Record<string, number> {
  const ids = new Set(steps.map((s) => s.step_id));
  const layer: Record<string, number> = Object.fromEntries(steps.map((s) => [s.step_id, 0]));
  for (let i = 0; i < steps.length; i++) {
    let moved = false;
    for (const s of steps)
      for (const n of s.next_steps)
        if (ids.has(n) && layer[n] < layer[s.step_id] + 1 && layer[s.step_id] + 1 < steps.length) {
          layer[n] = layer[s.step_id] + 1;
          moved = true;
        }
    if (!moved) break;
  }
  return layer;
}

/**
 * Граф процесса. Без `resolved` — As-Is; с `resolved` — тот же граф с параметрами To-Be
 * (структура не меняется, меняются только значения на узлах).
 */
export default function ProcessGraph({ steps, resolved, flagged }: {
  steps: StepModel[];
  resolved?: Record<string, ResolvedStep>;
  flagged?: Set<string>;
}) {
  const layer = layers(steps);
  const groups: Record<number, StepModel[]> = {};
  for (const s of steps) (groups[layer[s.step_id]] ??= []).push(s);

  const nodes: Node<NodeData>[] = steps.map((s) => {
    const group = groups[layer[s.step_id]];
    const idx = group.indexOf(s);
    return {
      id: s.step_id,
      type: "step",
      position: { x: (idx - (group.length - 1) / 2) * (NODE_W + GAP_X), y: layer[s.step_id] * PITCH_Y },
      data: { step: s, after: resolved?.[s.step_id], flagged: !!flagged?.has(s.step_id) },
    };
  });

  const ids = new Set(steps.map((s) => s.step_id));
  const edges: Edge[] = steps.flatMap((s) =>
    s.next_steps.filter((n) => ids.has(n)).map((n) => ({
      id: `${s.step_id}-${n}`,
      source: s.step_id,
      target: n,
      type: "smoothstep",
      markerEnd: { type: MarkerType.ArrowClosed, color: "#a91f32" },
      style: { stroke: "#a91f32", strokeWidth: 1.6 },
    }))
  );

  const depth = Math.max(...Object.values(layer), 0) + 1;
  const height = Math.min(Math.max(depth * PITCH_Y, 320), 640);

  return (
    <div className="flow-wrap" style={{ height }} role="img" aria-label="Граф процесса">
      <ReactFlow
        key={steps.map((s) => s.step_id).join("|")}
        nodes={nodes}
        edges={edges}
        nodeTypes={nodeTypes}
        fitView
        fitViewOptions={{ padding: 0.12 }}
        minZoom={0.3}
        nodesDraggable={false}
        nodesConnectable={false}
        elementsSelectable={false}
        zoomOnScroll={false}
        preventScrolling={false}
      >
        <Background color="#f0d7da" gap={20} />
        <Controls showInteractive={false} />
      </ReactFlow>
    </div>
  );
}
