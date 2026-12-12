import axios from "axios";

const SPRING_API_URL =
  process.env.REACT_APP_API_BASE_URL || "http://localhost:8080";
const DIRECT_RAG_URL =
  process.env.REACT_APP_RAG_BASE_URL || "http://localhost:8000";

const springClient = axios.create({
  baseURL: SPRING_API_URL,
  timeout: 60000,
});

const directRagClient = axios.create({
  baseURL: DIRECT_RAG_URL,
  timeout: 60000,
});

async function withRagFallback(requestFn) {
  try {
    return await requestFn(springClient);
  } catch (err) {
    // If Spring Boot (port 8080) is not running (e.g., MySQL stopped), fall back directly to FastAPI (8000).
    if (!err.response) {
      return await requestFn(directRagClient);
    }
    throw err;
  }
}

export async function getHealthStatus() {
  return withRagFallback(async (client) => {
    const response = await client.get("/api/health");
    return response.data;
  });
}

export async function sendChatQuestion(question) {
  return withRagFallback(async (client) => {
    const response = await client.post("/api/chat", { question });
    return response.data;
  });
}

export async function listDocuments() {
  return withRagFallback(async (client) => {
    const response = await client.get("/api/documents");
    return response.data;
  });
}

export async function uploadDocument(file, onUploadProgress) {
  return withRagFallback(async (client) => {
    const formData = new FormData();
    formData.append("file", file);
    const response = await client.post("/api/documents/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      onUploadProgress,
    });
    return response.data;
  });
}

export async function deleteDocument(documentId) {
  return withRagFallback(async (client) => {
    const response = await client.delete(`/api/documents/${documentId}`);
    return response.data;
  });
}

// Existing Spring Boot Task Management API helpers
export async function getTasks() {
  const response = await springClient.get("/api/tasks");
  return response.data;
}

export async function getUsers() {
  const response = await springClient.get("/api/users");
  return response.data;
}

export async function createTaskUser(user) {
  const response = await springClient.post("/api/users", user);
  return response.data;
}

export async function createTaskForUser(userId, task) {
  const response = await springClient.post(`/api/users/${userId}/tasks`, task);
  return response.data;
}

export async function completeTask(taskId) {
  const response = await springClient.put(`/api/tasks/${taskId}/complete`);
  return response.data;
}

export async function deleteTask(taskId) {
  const response = await springClient.delete(`/api/tasks/${taskId}`);
  return response.data;
}

export default springClient;
