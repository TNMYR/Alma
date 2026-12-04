import ReactFlow, { Background, Controls, type Node, type Edge } from "reactflow";
import "reactflow/dist/style.css";
import type { ProcessModel } from "../types";

export default function ProcessGraph({ process }: { process: ProcessModel }) {
    const nodes: Node[] = process.steps.map((s, i) => ({
        id: s.step_id,
        position: { x: 0, y: i * 120 },
        data: {
            label: `${s.name}\nработа: ${s.processing_min} мин\nожидание: ${s.waiting_min} мин`,
        },
    }));

    const edges: Edge[] = process.steps.flatMap((s) =>
        s.next_steps.map((n) => ({ id: `${s.step_id}-${n}`, source: s.step_id, target: n }))
    );

    return (
        <div style={{ height: 500 }}>
            <ReactFlow nodes={nodes} edges={edges} fitView>
                <Background />
                <Controls />
            </ReactFlow>
        </div>
    );
}