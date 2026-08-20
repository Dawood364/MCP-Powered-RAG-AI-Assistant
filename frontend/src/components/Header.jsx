import { Bot, Settings, CircleUserRound } from "lucide-react";

export default function Header() {
  return (
    <header className="h-16 border-b border-slate-800 bg-slate-950 px-6 flex items-center justify-between">

      {/* Left */}
      <div className="flex items-center gap-3">

        <div className="w-10 h-10 rounded-xl bg-blue-600 flex items-center justify-center">
          <Bot size={22} />
        </div>

        <div>
          <h1 className="font-semibold text-lg">
            AI Personal Workspace
          </h1>

          <p className="text-xs text-slate-400">
            Auto Mode
          </p>
        </div>

      </div>

      {/* Right */}
      <div className="flex items-center gap-3">

        <button
          className="
            w-10
            h-10
            rounded-xl
            bg-slate-800
            hover:bg-slate-700
            transition
            flex
            items-center
            justify-center
          "
        >
          <Settings size={18} />
        </button>

        <button
          className="
            w-10
            h-10
            rounded-xl
            bg-slate-800
            hover:bg-slate-700
            transition
            flex
            items-center
            justify-center
          "
        >
          <CircleUserRound size={20} />
        </button>

      </div>

    </header>
  );
}