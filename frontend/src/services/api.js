import axios from "axios";


const api = axios.create({
  baseURL: "http://127.0.0.1:8000/api/v1",

  headers: {
    "Content-Type": "application/json",
  },

  timeout: 300000,
});


// ============================================================
// SEND CHAT MESSAGE
// ============================================================

export async function sendMessage(
  message,
  tool = "auto",
  documentSource = null
) {
  try {

    const payload = {
      message: message.trim(),

      tool,

      document_source:
        documentSource &&
        documentSource.trim()
          ? documentSource.trim()
          : null,
    };

    console.log(
      "Sending chat request:",
      payload
    );

    const response = await api.post(
      "/chat",
      payload
    );

    return response.data.response;

  } catch (error) {

    if (error.response) {

      const detail =
        error.response.data?.detail;

      throw new Error(
        detail ||
        `Server error: ${error.response.status}`
      );
    }

    if (
      error.code ===
      "ECONNABORTED"
    ) {

      throw new Error(
        "The AI took too long to respond. Please try again."
      );
    }

    if (error.request) {

      throw new Error(
        "Could not connect to the AI server. " +
        "Please make sure the FastAPI backend is running."
      );
    }

    throw new Error(
      error.message ||
      "Something went wrong while sending the message."
    );
  }
}


// ============================================================
// DOCUMENT UPLOAD
// ============================================================

export async function uploadDocument(
  file
) {

  if (!file) {

    throw new Error(
      "No document selected."
    );
  }

  try {

    const formData =
      new FormData();

    formData.append(
      "file",
      file
    );

    const response =
      await api.post(
        "/documents/upload",
        formData,
        {
          headers: {
            "Content-Type":
              "multipart/form-data",
          },

          timeout: 300000,
        }
      );

    return response.data;

  } catch (error) {

    if (error.response) {

      const detail =
        error.response.data?.detail;

      throw new Error(
        detail ||
        `Upload failed: ${error.response.status}`
      );
    }

    if (
      error.code ===
      "ECONNABORTED"
    ) {

      throw new Error(
        "Document upload timed out. Please try again."
      );
    }

    if (error.request) {

      throw new Error(
        "Could not connect to the AI server. " +
        "Please make sure the FastAPI backend is running."
      );
    }

    throw new Error(
      error.message ||
      "Something went wrong while uploading the document."
    );
  }
}


// ============================================================
// GET INDEXED DOCUMENTS
// ============================================================

export async function getDocuments() {

  try {

    const response =
      await api.get(
        "/documents"
      );

    return (
      response.data?.documents ||
      []
    );

  } catch (error) {

    if (error.response) {

      const detail =
        error.response.data?.detail;

      throw new Error(
        detail ||
        `Could not load documents: ${error.response.status}`
      );
    }

    if (error.request) {

      throw new Error(
        "Could not connect to the AI server."
      );
    }

    throw new Error(
      error.message ||
      "Could not load documents."
    );
  }
}


// ============================================================
// DELETE DOCUMENT
// ============================================================

export async function deleteDocument(
  source
) {

  if (!source || !source.trim()) {

    throw new Error(
      "Document name is required."
    );
  }

  try {

    const encodedSource =
      encodeURIComponent(
        source.trim()
      );

    const response =
      await api.delete(
        `/documents/${encodedSource}`
      );

    return response.data;

  } catch (error) {

    if (error.response) {

      const detail =
        error.response.data?.detail;

      throw new Error(
        detail ||
        `Could not delete document: ${error.response.status}`
      );
    }

    if (error.request) {

      throw new Error(
        "Could not connect to the AI server."
      );
    }

    throw new Error(
      error.message ||
      "Could not delete document."
    );
  }
}


// ============================================================
// EXPORT
// ============================================================

export default api;