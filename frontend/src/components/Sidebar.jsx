import {
  useEffect,
  useState,
} from "react";

import {
  Plus,
  MessageSquare,
  FileText,
  RefreshCw,
  X,
} from "lucide-react";

import {
  getDocuments,
  deleteDocument,
} from "../services/api";


export default function Sidebar({
  activeDocument = null,
  onDocumentSelect,
  onNewChat,
  documentsRefreshKey = 0,
}) {
  const [
    documents,
    setDocuments,
  ] = useState([]);

  const [
    loadingDocuments,
    setLoadingDocuments,
  ] = useState(false);

  const [
    documentError,
    setDocumentError,
  ] = useState("");

  const [
    deletingDocument,
    setDeletingDocument,
  ] = useState(null);


  // ============================================================
  // LOAD DOCUMENTS
  // ============================================================

  const loadDocuments = async () => {
    setLoadingDocuments(true);
    setDocumentError("");

    try {
      const result = await getDocuments();

      setDocuments(
        Array.isArray(result)
          ? result
          : []
      );

    } catch (error) {
      console.error(
        "Could not load documents:",
        error
      );

      setDocumentError(
        error.message ||
        "Could not load documents."
      );

    } finally {
      setLoadingDocuments(false);
    }
  };


  // ============================================================
  // LOAD ON START / REFRESH
  // ============================================================

  useEffect(() => {
    loadDocuments();
  }, [documentsRefreshKey]);


  // ============================================================
  // DOCUMENT CLICK
  // ============================================================

  const handleDocumentClick = (
    document
  ) => {
    if (!onDocumentSelect) {
      return;
    }

    onDocumentSelect(
      document.source
    );
  };


  // ============================================================
  // DELETE DOCUMENT
  // ============================================================

  const handleDeleteDocument = async (
    event,
    document
  ) => {
    // IMPORTANT:
    // Prevent the document row itself from
    // being selected when clicking X.
    event.stopPropagation();

    if (!document?.source) {
      return;
    }

    const filename =
      document.source;

    // Prevent multiple delete requests.
    if (deletingDocument === filename) {
      return;
    }

    // Confirmation before permanent deletion.
    const confirmed =
      window.confirm(
        `Delete "${filename}" permanently?\n\n` +
        "This will remove the document from your " +
        "uploaded files and from the RAG vector store."
      );

    if (!confirmed) {
      return;
    }

    setDeletingDocument(filename);
    setDocumentError("");

    try {
      await deleteDocument(filename);

      // Remove from sidebar immediately.
      setDocuments((previous) =>
        previous.filter(
          (item) =>
            item.source !== filename
        )
      );

      // If deleted document was active,
      // clear the active document.
      if (
        activeDocument === filename &&
        onDocumentSelect
      ) {
        onDocumentSelect(null);
      }

    } catch (error) {
      console.error(
        "Could not delete document:",
        error
      );

      setDocumentError(
        error.message ||
        "Could not delete document."
      );

    } finally {
      setDeletingDocument(null);
    }
  };


  return (
    <aside
      className="
        flex
        h-screen
        w-72
        shrink-0
        flex-col
        border-r
        border-slate-800
        bg-slate-950
      "
    >

      {/* ======================================================
          LOGO
      ====================================================== */}

      <div
        className="
          border-b
          border-slate-800
          p-6
        "
      >
        <h1
          className="
            text-xl
            font-bold
            text-white
          "
        >
          AI Workspace
        </h1>

        <p
          className="
            mt-1
            text-sm
            text-slate-400
          "
        >
          Personal AI Assistant
        </p>
      </div>


      {/* ======================================================
          NEW CHAT
      ====================================================== */}

      <div className="p-4">

        <button
          type="button"
          onClick={onNewChat}
          className="
            flex
            w-full
            items-center
            justify-center
            gap-2
            rounded-xl
            bg-slate-800
            py-3
            text-white
            transition
            hover:bg-slate-700
          "
        >
          <Plus size={18} />

          New Chat
        </button>

      </div>


      {/* ======================================================
          SIDEBAR CONTENT
      ====================================================== */}

      <div
        className="
          flex-1
          overflow-y-auto
          px-3
        "
      >

        {/* ====================================================
            RECENT CHATS
        ==================================================== */}

        <p
          className="
            mb-2
            px-2
            text-xs
            uppercase
            tracking-wide
            text-slate-500
          "
        >
          Recent Chats
        </p>


        {[
          "Python",
          "GitHub",
          "Weather",
        ].map((chat) => (

          <button
            type="button"
            key={chat}
            className="
              flex
              w-full
              items-center
              gap-3
              rounded-lg
              px-3
              py-3
              text-left
              text-slate-300
              transition
              hover:bg-slate-800
              hover:text-white
            "
          >
            <MessageSquare size={16} />

            {chat}
          </button>

        ))}


        {/* ====================================================
            DOCUMENTS
        ==================================================== */}

        <div className="mt-8">

          <div
            className="
              mb-2
              flex
              items-center
              justify-between
              px-2
            "
          >

            <p
              className="
                text-xs
                uppercase
                tracking-wide
                text-slate-500
              "
            >
              Documents
            </p>


            <button
              type="button"
              onClick={loadDocuments}
              disabled={
                loadingDocuments ||
                deletingDocument !== null
              }
              className="
                rounded-md
                p-1
                text-slate-500
                transition
                hover:bg-slate-800
                hover:text-slate-300
                disabled:opacity-40
              "
              title="Refresh documents"
            >

              <RefreshCw
                size={14}
                className={
                  loadingDocuments
                    ? "animate-spin"
                    : ""
                }
              />

            </button>

          </div>


          {/* ==================================================
              LOADING
          ================================================== */}

          {loadingDocuments &&
            documents.length === 0 && (

              <div
                className="
                  px-3
                  py-3
                  text-sm
                  text-slate-500
                "
              >
                Loading documents...
              </div>

            )}


          {/* ==================================================
              ERROR
          ================================================== */}

          {documentError && (

            <div
              className="
                mb-2
                rounded-lg
                border
                border-red-900/50
                bg-red-950/30
                px-3
                py-3
                text-xs
                text-red-400
              "
            >
              {documentError}
            </div>

          )}


          {/* ==================================================
              EMPTY
          ================================================== */}

          {!loadingDocuments &&
            !documentError &&
            documents.length === 0 && (

              <div
                className="
                  px-3
                  py-3
                  text-sm
                  text-slate-500
                "
              >
                No documents uploaded yet.
              </div>

            )}


          {/* ==================================================
              DOCUMENT LIST
          ================================================== */}

          <div className="space-y-1">

            {documents.map(
              (document) => {

                const isActive =
                  activeDocument ===
                  document.source;

                const isDeleting =
                  deletingDocument ===
                  document.source;

                return (

                  <div
                    key={
                      document.file_hash ||
                      document.source
                    }
                    className={`
                      group
                      flex
                      w-full
                      items-center
                      rounded-lg
                      transition
                      ${
                        isActive
                          ? "bg-blue-600/20"
                          : "hover:bg-slate-800"
                      }
                    `}
                  >

                    {/* ======================================
                        DOCUMENT BUTTON
                    ====================================== */}

                    <button
                      type="button"
                      onClick={() =>
                        handleDocumentClick(
                          document
                        )
                      }
                      disabled={isDeleting}
                      className={`
                        flex
                        min-w-0
                        flex-1
                        items-center
                        gap-3
                        rounded-l-lg
                        px-3
                        py-3
                        text-left
                        transition
                        disabled:cursor-not-allowed
                        disabled:opacity-50
                        ${
                          isActive
                            ? "text-blue-400"
                            : "text-slate-300 hover:text-white"
                        }
                      `}
                      title={
                        document.source
                      }
                    >

                      <FileText
                        size={17}
                        className="
                          shrink-0
                        "
                      />

                      <span
                        className="
                          min-w-0
                          flex-1
                          truncate
                          text-sm
                        "
                      >
                        {
                          document.source
                        }
                      </span>

                    </button>


                    {/* ======================================
                        DELETE BUTTON
                    ====================================== */}

                    <button
                      type="button"
                      onClick={(event) =>
                        handleDeleteDocument(
                          event,
                          document
                        )
                      }
                      disabled={isDeleting}
                      className="
                        mr-2
                        flex
                        h-7
                        w-7
                        shrink-0
                        items-center
                        justify-center
                        rounded-md
                        text-slate-500
                        opacity-0
                        transition
                        hover:bg-red-500/20
                        hover:text-red-400
                        group-hover:opacity-100
                        focus:opacity-100
                        disabled:cursor-not-allowed
                        disabled:opacity-50
                      "
                      title={
                        isDeleting
                          ? "Deleting..."
                          : "Delete document permanently"
                      }
                      aria-label={
                        `Delete ${document.source}`
                      }
                    >

                      {isDeleting ? (

                        <RefreshCw
                          size={14}
                          className="
                            animate-spin
                          "
                        />

                      ) : (

                        <X
                          size={15}
                        />

                      )}

                    </button>

                  </div>

                );
              }
            )}

          </div>

        </div>

      </div>


      {/* ======================================================
          FOOTER
      ====================================================== */}

      <div
        className="
          border-t
          border-slate-800
          p-4
        "
      >

        <p
          className="
            text-center
            text-xs
            text-slate-500
          "
        >
          AI Personal Workspace
        </p>

      </div>

    </aside>
  );
}