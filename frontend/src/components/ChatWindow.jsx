import Message from "./Message";


export default function ChatWindow({
  messages,
  loading = false,
}) {
  if (messages.length === 0) {
    return null;
  }


  return (
    <div className="mx-auto w-full max-w-4xl px-6 py-8">

      {messages.map((message, index) => (
        <Message
          key={`${message.role}-${index}`}
          role={message.role}
          content={message.content}
        />
      ))}


      {/* AI loading indicator */}

      {loading && (
        <div className="flex items-start gap-3 py-4">

          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-slate-700 text-sm">
            AI
          </div>


          <div className="rounded-2xl bg-slate-800 px-4 py-3">

            <div className="flex items-center gap-1">

              <span className="h-2 w-2 animate-bounce rounded-full bg-slate-400" />

              <span
                className="h-2 w-2 animate-bounce rounded-full bg-slate-400"
                style={{
                  animationDelay: "150ms",
                }}
              />

              <span
                className="h-2 w-2 animate-bounce rounded-full bg-slate-400"
                style={{
                  animationDelay: "300ms",
                }}
              />

            </div>

          </div>

        </div>
      )}

    </div>
  );
}