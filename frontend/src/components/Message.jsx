import ReactMarkdown from "react-markdown";

export default function Message({ role, content }) {
  const isUser = role === "user";

  return (
    <div
      className={`flex ${
        isUser ? "justify-end" : "justify-start"
      } mb-6`}
    >
      <div
        className={`
          max-w-3xl
          rounded-2xl
          px-5
          py-4
          shadow-md
          leading-7

          ${
            isUser
              ? "bg-blue-600 text-white"
              : "bg-slate-800 text-slate-100"
          }
        `}
      >
        {isUser ? (
          <p className="whitespace-pre-wrap">
            {content}
          </p>
        ) : (
          <div className="prose prose-invert max-w-none">
            <ReactMarkdown
              components={{
                p({ children }) {
                  return (
                    <p className="mb-3 last:mb-0">
                      {children}
                    </p>
                  );
                },

                h1({ children }) {
                  return (
                    <h1 className="mb-3 text-xl font-bold">
                      {children}
                    </h1>
                  );
                },

                h2({ children }) {
                  return (
                    <h2 className="mb-3 text-lg font-bold">
                      {children}
                    </h2>
                  );
                },

                h3({ children }) {
                  return (
                    <h3 className="mb-2 text-base font-semibold">
                      {children}
                    </h3>
                  );
                },

                ul({ children }) {
                  return (
                    <ul className="mb-3 ml-5 list-disc space-y-1">
                      {children}
                    </ul>
                  );
                },

                ol({ children }) {
                  return (
                    <ol className="mb-3 ml-5 list-decimal space-y-1">
                      {children}
                    </ol>
                  );
                },

                li({ children }) {
                  return <li>{children}</li>;
                },

                strong({ children }) {
                  return (
                    <strong className="font-semibold text-white">
                      {children}
                    </strong>
                  );
                },

                code({ inline, children }) {
                  if (inline) {
                    return (
                      <code className="rounded bg-slate-900 px-1.5 py-0.5 text-sm">
                        {children}
                      </code>
                    );
                  }

                  return (
                    <pre className="mt-3 mb-4 overflow-x-auto rounded-xl bg-slate-950 p-4 text-sm">
                      <code>{children}</code>
                    </pre>
                  );
                },

                blockquote({ children }) {
                  return (
                    <blockquote className="my-3 border-l-4 border-slate-600 pl-4 italic text-slate-300">
                      {children}
                    </blockquote>
                  );
                },
              }}
            >
              {content}
            </ReactMarkdown>
          </div>
        )}
      </div>
    </div>
  );
}