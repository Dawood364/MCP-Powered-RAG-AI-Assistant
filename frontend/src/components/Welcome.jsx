import { Bot } from "lucide-react";

export default function Welcome() {
  return (
    <div className="flex-1 flex items-center justify-center px-6">

      <div className="max-w-3xl w-full text-center">

        {/* Logo */}
        <div className="mx-auto mb-8 flex h-20 w-20 items-center justify-center rounded-3xl bg-gradient-to-r from-blue-600 to-cyan-500 shadow-lg">
          <Bot size={42} />
        </div>

        {/* Title */}
        <h1 className="text-5xl font-bold tracking-tight">
          AI Personal Workspace
        </h1>

        {/* Subtitle */}
        <p className="mt-5 text-lg text-slate-400">
          Your intelligent AI assistant powered by local LLMs and MCP tools.
        </p>

        {/* MCP Cards */}
        <div className="mt-14 grid grid-cols-2 gap-5 md:grid-cols-4">

          <div className="rounded-2xl border border-slate-800 bg-slate-900 p-6 transition hover:border-blue-500 hover:bg-slate-800">
            <div className="text-3xl">🧮</div>
            <h3 className="mt-3 font-semibold">
              Calculator
            </h3>
            <p className="mt-2 text-sm text-slate-400">
              Perform instant calculations.
            </p>
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-900 p-6 transition hover:border-blue-500 hover:bg-slate-800">
            <div className="text-3xl">🌤</div>
            <h3 className="mt-3 font-semibold">
              Weather
            </h3>
            <p className="mt-2 text-sm text-slate-400">
              Get live weather updates.
            </p>
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-900 p-6 transition hover:border-blue-500 hover:bg-slate-800">
            <div className="text-3xl">🐙</div>
            <h3 className="mt-3 font-semibold">
              GitHub
            </h3>
            <p className="mt-2 text-sm text-slate-400">
              Access repositories and profile.
            </p>
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-900 p-6 transition hover:border-blue-500 hover:bg-slate-800">
            <div className="text-3xl">📧</div>
            <h3 className="mt-3 font-semibold">
              Gmail
            </h3>
            <p className="mt-2 text-sm text-slate-400">
              Read and manage emails.
            </p>
          </div>

        </div>

      </div>

    </div>
  );
}