import {
  useRef,
  useState,
  useEffect,
} from "react";

import {
  Plus,
  SendHorizontal,
} from "lucide-react";

import ToolMenu from "./ToolMenu";
import ToolChip from "./ToolChip";

import {
  uploadDocument,
} from "../services/api";


const DEFAULT_TOOL = {
  id: "auto",
  name: "Auto",
  icon: "🤖",
};


// Maximum textarea height.
// After this height, textarea itself scrolls.
const MAX_TEXTAREA_HEIGHT = 180;


export default function ChatInput({
  onSend,
  activeDocument,
  onDocumentUploaded,
  disabled = false,
}) {

  const [
    message,
    setMessage,
  ] = useState("");

  const [
    menuOpen,
    setMenuOpen,
  ] = useState(false);

  const [
    selectedTool,
    setSelectedTool,
  ] = useState(DEFAULT_TOOL);

  const [
    uploading,
    setUploading,
  ] = useState(false);

  const [
    uploadStatus,
    setUploadStatus,
  ] = useState("");

  const fileInputRef =
    useRef(null);

  const textareaRef =
    useRef(null);


  // ============================================================
  // AUTO RESIZE TEXTAREA
  // ============================================================

  const resizeTextarea = () => {

    const textarea =
      textareaRef.current;

    if (!textarea) {
      return;
    }

    // Reset height first so it can shrink
    // when text is deleted.
    textarea.style.height = "auto";

    const newHeight = Math.min(
      textarea.scrollHeight,
      MAX_TEXTAREA_HEIGHT
    );

    textarea.style.height =
      `${newHeight}px`;

    // Once the maximum height is reached,
    // allow internal scrolling.
    textarea.style.overflowY =
      textarea.scrollHeight >
      MAX_TEXTAREA_HEIGHT
        ? "auto"
        : "hidden";
  };


  // ============================================================
  // RESIZE WHEN MESSAGE CHANGES
  // ============================================================

  useEffect(() => {

    resizeTextarea();

  }, [message]);


  // ============================================================
  // SUBMIT
  // ============================================================

  const handleSubmit = () => {

    if (
      disabled ||
      uploading
    ) {
      return;
    }

    const trimmedMessage =
      message.trim();

    if (!trimmedMessage) {
      return;
    }

    console.log(
      "Sending message:",
      trimmedMessage
    );

    console.log(
      "Active document:",
      activeDocument
    );

    onSend(
      trimmedMessage,
      selectedTool.id,
      activeDocument || null
    );

    setMessage("");

    // Reset textarea after sending.
    requestAnimationFrame(() => {

      const textarea =
        textareaRef.current;

      if (!textarea) {
        return;
      }

      textarea.style.height =
        "auto";

      textarea.style.overflowY =
        "hidden";

    });
  };


  // ============================================================
  // TOOL SELECT
  // ============================================================

  const handleToolSelect = (
    tool
  ) => {

    if (
      tool.id === "upload"
    ) {

      setMenuOpen(false);
      setUploadStatus("");

      fileInputRef.current?.click();

      return;
    }

    setSelectedTool(tool);
    setMenuOpen(false);
  };


  // ============================================================
  // FILE SELECTED
  // ============================================================

  const handleFileChange = async (
    event
  ) => {

    const file =
      event.target.files?.[0];

    // Allow selecting the same file again.
    event.target.value = "";

    if (!file) {
      return;
    }

    setUploading(true);

    setUploadStatus(
      `Uploading ${file.name}...`
    );

    try {

      const result =
        await uploadDocument(file);

      console.log(
        "Upload result:",
        result
      );


      // Tell parent which document
      // is now active.
      if (
        onDocumentUploaded
      ) {

        onDocumentUploaded(
          file.name
        );
      }


      const chunks =
        result?.chunks ?? 0;


      if (
        result?.already_indexed
      ) {

        setUploadStatus(
          `${file.name} is already indexed.`
        );

      } else {

        setUploadStatus(
          `${file.name} uploaded successfully` +
          (
            chunks
              ? ` (${chunks} chunks indexed)`
              : ""
          )
        );
      }

    } catch (error) {

      console.error(
        "Document upload error:",
        error
      );

      setUploadStatus(
        error.message ||
        "Document upload failed."
      );

    } finally {

      setUploading(false);
    }
  };


  // ============================================================
  // RESET TOOL
  // ============================================================

  const handleRemoveTool = () => {

    setSelectedTool(
      DEFAULT_TOOL
    );
  };


  return (

    <div
      className="
        shrink-0
        border-t
        border-slate-800
        bg-slate-950
        px-4
        py-4
        sm:px-5
      "
    >

      <div
        className="
          relative
          mx-auto
          max-w-4xl
        "
      >

        {/* ====================================================
            HIDDEN FILE PICKER
        ==================================================== */}

        <input
          ref={fileInputRef}
          type="file"
          accept="
            .pdf,
            .docx,
            .txt,
            .md,
            .py,
            .js,
            .ts,
            .json,
            .yaml,
            .yml
          "
          onChange={
            handleFileChange
          }
          className="hidden"
        />


        {/* ====================================================
            ACTIVE DOCUMENT
        ==================================================== */}

        {activeDocument && (

          <div
            className="
              mb-3
              flex
              min-w-0
              items-center
              gap-2
              rounded-xl
              border
              border-slate-800
              bg-slate-900
              px-4
              py-3
              text-sm
            "
          >

            <span
              className="
                shrink-0
                text-slate-400
              "
            >
              Document:
            </span>

            <span
              className="
                min-w-0
                truncate
                font-medium
                text-white
              "
            >
              {activeDocument}
            </span>

          </div>

        )}


        {/* ====================================================
            UPLOAD STATUS
        ==================================================== */}

        {uploadStatus && (

          <div
            className="
              mb-3
              rounded-xl
              border
              border-slate-800
              bg-slate-900
              px-4
              py-3
              text-sm
              text-slate-300
            "
          >
            {uploadStatus}
          </div>

        )}


        {/* ====================================================
            SELECTED TOOL
        ==================================================== */}

        <ToolChip
          tool={selectedTool}
          onRemove={
            handleRemoveTool
          }
        />


        {/* ====================================================
            TOOL MENU
        ==================================================== */}

        <ToolMenu
          open={menuOpen}
          onClose={() =>
            setMenuOpen(false)
          }
          onSelect={
            handleToolSelect
          }
        />


        {/* ====================================================
            CHAT INPUT
        ==================================================== */}

        <div
          className={`
            flex
            items-end
            gap-2
            rounded-3xl
            border
            border-slate-700
            bg-slate-900
            px-3
            py-3
            transition
            focus-within:border-slate-600
            ${
              disabled ||
              uploading
                ? "opacity-70"
                : ""
            }
          `}
        >

          {/* ==================================================
              PLUS / TOOL BUTTON
          ================================================== */}

          <button
            type="button"
            disabled={
              disabled ||
              uploading
            }
            onClick={() =>
              setMenuOpen(
                (prev) => !prev
              )
            }
            className="
              flex
              h-10
              w-10
              shrink-0
              items-center
              justify-center
              rounded-full
              bg-slate-800
              text-slate-200
              transition
              hover:bg-slate-700
              disabled:cursor-not-allowed
              disabled:opacity-50
            "
            aria-label="Select tool"
          >

            <Plus size={20} />

          </button>


          {/* ==================================================
              TEXTAREA
          ================================================== */}

          <textarea
            ref={textareaRef}
            rows={1}
            value={message}
            disabled={
              disabled ||
              uploading
            }
            placeholder={
              uploading
                ? "Uploading document..."
                : disabled
                ? "Assistant is thinking..."
                : "Ask anything..."
            }
            onChange={(event) => {

              setMessage(
                event.target.value
              );

            }}
            onKeyDown={(event) => {

              // Enter = Send
              //
              // Shift + Enter = New line

              if (
                event.key === "Enter" &&
                !event.shiftKey
              ) {

                event.preventDefault();

                handleSubmit();

              }

            }}
            className="
              min-h-[24px]
              max-h-[180px]
              flex-1
              resize-none
              overflow-y-hidden
              bg-transparent
              px-1
              py-2
              text-[15px]
              leading-6
              text-white
              outline-none
              placeholder:text-slate-500
              disabled:cursor-not-allowed
            "
            style={{
              height: "24px",
            }}
          />


          {/* ==================================================
              SEND BUTTON
          ================================================== */}

          <button
            type="button"
            disabled={
              disabled ||
              uploading ||
              !message.trim()
            }
            onClick={
              handleSubmit
            }
            className="
              flex
              h-10
              w-10
              shrink-0
              items-center
              justify-center
              rounded-full
              bg-blue-600
              text-white
              transition
              hover:bg-blue-500
              disabled:cursor-not-allowed
              disabled:opacity-40
            "
            aria-label="Send message"
          >

            <SendHorizontal
              size={18}
            />

          </button>

        </div>


        {/* ====================================================
            SMALL HINT
        ==================================================== */}

        <p
          className="
            mt-2
            text-center
            text-[11px]
            text-slate-600
          "
        >
          Enter to send · Shift + Enter for a new line
        </p>

      </div>

    </div>
  );
}