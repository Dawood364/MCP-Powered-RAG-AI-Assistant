import { useState } from "react";

import Sidebar from "./components/Sidebar";
import Header from "./components/Header";
import Welcome from "./components/Welcome";
import ChatInput from "./components/ChatInput";
import ChatWindow from "./components/ChatWindow";

import { sendMessage } from "./services/api";


export default function App() {
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);

  // ========================================
  // UPLOADED DOCUMENTS
  // ========================================

  const [documents, setDocuments] = useState([]);

  // Currently selected document
  const [activeDocument, setActiveDocument] = useState(null);


  // ========================================
  // DOCUMENT UPLOADED
  // ========================================

  function handleDocumentUploaded(filename) {
    if (!filename || !filename.trim()) {
      return;
    }

    const documentName = filename.trim();

    // Add document to sidebar if it isn't already there
    setDocuments((prev) => {
      const alreadyExists = prev.some(
        (document) => document === documentName
      );

      if (alreadyExists) {
        return prev;
      }

      return [...prev, documentName];
    });

    // Make newly uploaded document active
    setActiveDocument(documentName);

    console.log(
      "Document uploaded:",
      documentName
    );

    console.log(
      "Active document:",
      documentName
    );
  }


  // ========================================
  // SELECT DOCUMENT FROM SIDEBAR
  // ========================================

  function handleSelectDocument(filename) {
    if (!filename) {
      return;
    }

    setActiveDocument(filename);

    console.log(
      "Selected document:",
      filename
    );
  }


  // ========================================
  // SEND MESSAGE
  // ========================================

  async function handleSend(
    message,
    tool = "auto",
    documentSource = null
  ) {
    if (
      !message ||
      !message.trim() ||
      loading
    ) {
      return;
    }

    const userMessage = message.trim();

    // Use explicitly provided document first.
    // Otherwise use currently active document.
    const selectedDocument =
      documentSource ||
      activeDocument ||
      null;


    console.log(
      "================================"
    );

    console.log(
      "Sending chat request"
    );

    console.log(
      "Message:",
      userMessage
    );

    console.log(
      "Tool:",
      tool
    );

    console.log(
      "Document source:",
      selectedDocument
    );

    console.log(
      "================================"
    );


    // ======================================
    // ADD USER MESSAGE
    // ======================================

    setMessages((prev) => [
      ...prev,
      {
        role: "user",
        content: userMessage,
      },
    ]);

    setLoading(true);


    try {

      // ====================================
      // SEND TO BACKEND
      // ====================================

      const reply = await sendMessage(
        userMessage,
        tool,
        selectedDocument
      );


      // ====================================
      // ADD ASSISTANT RESPONSE
      // ====================================

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: reply,
        },
      ]);

    } catch (error) {

      console.error(
        "Chat request failed:",
        error
      );

      const errorMessage =
        error?.message ||
        "Unable to connect to the backend.";

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content:
            `❌ ${errorMessage}`,
        },
      ]);

    } finally {

      setLoading(false);

    }
  }


  // ========================================
  // CLEAR CHAT
  // ========================================

  function handleClearChat() {
    if (loading) {
      return;
    }

    setMessages([]);
  }


  // ========================================
  // UI
  // ========================================

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-slate-900 text-white">

      {/* ====================================
          SIDEBAR
          ==================================== */}

      <Sidebar
        documents={documents}
        activeDocument={activeDocument}
        onSelectDocument={handleSelectDocument}
        onClearChat={handleClearChat}
        disabled={loading}
      />


      {/* ====================================
          MAIN CONTENT
          ==================================== */}

      <main className="flex min-w-0 flex-1 flex-col">

        {/* Header */}

        <Header />


        {/* ==================================
            CHAT AREA
            ================================== */}

        <section className="min-h-0 flex-1 overflow-y-auto">

          {messages.length === 0 ? (

            <Welcome />

          ) : (

            <ChatWindow
              messages={messages}
              loading={loading}
            />

          )}

        </section>


        {/* ==================================
            CHAT INPUT
            ================================== */}

        <ChatInput
          onSend={handleSend}

          activeDocument={
            activeDocument
          }

          onDocumentUploaded={
            handleDocumentUploaded
          }

          disabled={loading}
        />

      </main>

    </div>
  );
}