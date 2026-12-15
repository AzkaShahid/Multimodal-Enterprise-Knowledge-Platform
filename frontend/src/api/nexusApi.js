
import client from "./client";

const data = (request) =>
  request.then((response) => response.data);


// Authentication

export function login(email, password) {
  const form = new URLSearchParams();

  form.append("username", email);
  form.append("password", password);

  return data(
    client.post("/auth/login", form, {
      headers: {
        "Content-Type":
          "application/x-www-form-urlencoded",
      },
    })
  );
}

export const getCurrentUser = () =>
  data(client.get("/auth/me"));

export const getUsers = () =>
  data(client.get("/auth/users"));

export const createUser = (payload) =>
  data(client.post("/auth/users", payload));


// Dashboard

export const getHealth = () =>
  data(client.get("/health"));

export const getOverview = () =>
  data(client.get("/dashboard/overview"));

export const getAuditLogs = (limit = 100) =>
  data(
    client.get("/dashboard/audit-logs", {
      params: { limit },
    })
  );


// Documents

export const getDocuments = () =>
  data(client.get("/documents"));

export const getManagedDocuments = () =>
  data(client.get("/documents/managed"));

export function uploadDocument(
  file,
  department,
  visibility
) {
  const form = new FormData();

  form.append("file", file);
  form.append("department", department);
  form.append("visibility", visibility);

  return data(
    client.post("/documents/upload", form)
  );
}

export const deleteDocument = (id) =>
  data(client.delete(`/documents/${id}`));

export const updateDocumentAccess = (id, payload) =>
  data(
    client.patch(
      `/documents/${id}/access`,
      payload
    )
  );

export const getPermissions = (id) =>
  data(
    client.get(`/documents/${id}/permissions`)
  );

export const grantPermission = (id, userId) =>
  data(
    client.post(
      `/documents/${id}/permissions`,
      { user_id: userId }
    )
  );

export const revokePermission = (id, userId) =>
  data(
    client.delete(
      `/documents/${id}/permissions/${userId}`
    )
  );

export async function downloadDocument(id, filename) {
  const response = await client.get(
    `/documents/${id}/download`,
    { responseType: "blob" }
  );

  const url = URL.createObjectURL(response.data);

  const anchor = document.createElement("a");

  anchor.href = url;
  anchor.download = filename;

  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();

  setTimeout(() => URL.revokeObjectURL(url), 1000);
}


// Conversations

export const getConversations = () =>
  data(client.get("/conversations"));

export const createConversation = (title) =>
  data(
    client.post("/conversations", { title })
  );

export const getMessages = (id) =>
  data(
    client.get(`/conversations/${id}/messages`)
  );

export const sendMessage = (id, payload) =>
  data(
    client.post(
      `/conversations/${id}/messages`,
      payload
    )
  );

export const deleteConversation = (id) =>
  data(client.delete(`/conversations/${id}`));
