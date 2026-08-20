import {
  Calculator,
  CloudSun,
  GitBranch,
  Mail,
  Music2,
  Upload,
} from "lucide-react";

const tools = [
  {
    id: "auto",
    name: "Auto",
    description: "Let AI choose the best tool",
    icon: "🤖",
  },
  {
    id: "upload",
    name: "Upload Document",
    description: "Upload PDF, DOCX, TXT and more",
    icon: <Upload size={18} />,
  },
  {
    id: "calculator",
    name: "Calculator",
    description: "Perform calculations",
    icon: <Calculator size={18} />,
  },
  {
    id: "weather",
    name: "Weather",
    description: "Current weather information",
    icon: <CloudSun size={18} />,
  },
  {
    id: "github",
    name: "GitHub",
    description: "Repositories & profile",
    icon: <GitBranch size={18} />,
  },
  {
    id: "gmail",
    name: "Gmail",
    description: "Read unread emails",
    icon: <Mail size={18} />,
  },
  {
    id: "spotify",
    name: "Spotify",
    description: "Play and control Spotify",
    icon: <Music2 size={18} />,
  },
];

export default function ToolMenu({
  open,
  onClose,
  onSelect,
}) {
  if (!open) return null;

  return (
    <div className="absolute bottom-20 left-0 w-80 overflow-hidden rounded-2xl border border-slate-700 bg-slate-900 shadow-2xl">
      <div className="border-b border-slate-800 px-5 py-4">
        <h2 className="font-semibold">
          MCP Tools
        </h2>
      </div>

      <div className="p-2">
        {tools.map((tool) => (
          <button
            key={tool.id}
            type="button"
            onClick={() => {
              onSelect(tool);
              onClose();
            }}
            className="
              flex
              w-full
              items-center
              gap-4
              rounded-xl
              p-3
              transition
              hover:bg-slate-800
            "
          >
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-slate-800">
              {tool.icon}
            </div>

            <div className="text-left">
              <h3 className="font-medium">
                {tool.name}
              </h3>

              <p className="text-sm text-slate-400">
                {tool.description}
              </p>
            </div>
          </button>
        ))}
      </div>
    </div>
  );
}