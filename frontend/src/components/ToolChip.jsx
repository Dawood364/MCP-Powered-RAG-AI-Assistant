import { X } from "lucide-react";

export default function ToolChip({ tool, onRemove }) {
  if (!tool || tool.id === "auto") return null;

  return (
    <div className="mb-3 flex">
      <div className="flex items-center gap-2 rounded-full border border-slate-700 bg-slate-800 px-4 py-2">

        <span className="text-lg">
          {tool.icon}
        </span>

        <span className="text-sm font-medium">
          {tool.name}
        </span>

        <button
          onClick={onRemove}
          className="rounded-full p-1 transition hover:bg-slate-700"
        >
          <X size={14} />
        </button>

      </div>
    </div>
  );
}