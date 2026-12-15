
import {
  useEffect,
  useState,
} from "react";

import {
  UserPlus,
  ShieldCheck,
  UserRound,
  Trash2,
  Plus,
} from "lucide-react";

import toast from "react-hot-toast";

import {
  getUsers,
  createUser,
  getDocuments,
  getPermissions,
  grantPermission,
  revokePermission,
} from "../api/nexusApi";

import { getErrorMessage } from "../api/client";
import useApiData from "../hooks/useApiData";

import {
  DEPARTMENTS,
  initials,
} from "../utils/format";

import {
  PageHeader,
  Modal,
  Loading,
  ErrorState,
  EmptyState,
  StatusBadge,
} from "../components/UI";

function CreateUserModal({ onClose, onSuccess }) {
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    role: "EMPLOYEE",
    department: "General",
  });

  const [busy, setBusy] = useState(false);

  function change(event) {
    setForm((previous) => ({
      ...previous,
      [event.target.name]: event.target.value,
    }));
  }

  async function submit(event) {
    event.preventDefault();

    setBusy(true);

    try {
      await createUser(form);

      toast.success("Enterprise user created");
      onSuccess();
    } catch (error) {
      toast.error(getErrorMessage(error));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Modal
      title="Create enterprise user"
      onClose={onClose}
      busy={busy}
    >
      <form className="form-stack" onSubmit={submit}>
        <label>
          Full name

          <input
            name="full_name"
            value={form.full_name}
            onChange={change}
            minLength={2}
            required
          />
        </label>

        <label>
          Email address

          <input
            name="email"
            type="email"
            value={form.email}
            onChange={change}
            required
          />
        </label>

        <label>
          Initial password

          <input
            name="password"
            type="password"
            value={form.password}
            onChange={change}
            minLength={12}
            maxLength={128}
            autoComplete="new-password"
            required
          />

          <small>At least 12 characters</small>
        </label>

        <label>
          Role

          <select
            name="role"
            value={form.role}
            onChange={change}
          >
            <option>EMPLOYEE</option>
            <option>MANAGER</option>
            <option>ADMIN</option>
          </select>
        </label>

        <label>
          Department

          <select
            name="department"
            value={form.department}
            onChange={change}
          >
            {DEPARTMENTS.map((item) => (
              <option key={item}>{item}</option>
            ))}
          </select>
        </label>

        <button
          className="btn btn-primary"
          disabled={busy}
        >
          {busy ? "Creating..." : "Create user"}
        </button>
      </form>
    </Modal>
  );
}

export default function AccessControl() {
  const users = useApiData(getUsers);
  const documents = useApiData(getDocuments);

  const [createOpen, setCreateOpen] =
    useState(false);

  const [documentId, setDocumentId] =
    useState("");

  const [userId, setUserId] = useState("");
  const [permissions, setPermissions] =
    useState([]);

  const [busy, setBusy] = useState(false);
  const [permissionLoading, setPermissionLoading] =
    useState(false);

  const [permissionError, setPermissionError] =
    useState("");

  useEffect(() => {
    let active = true;

    if (!documentId) {
      return () => {
        active = false;
      };
    }

    getPermissions(documentId)
      .then((result) => {
        if (active) setPermissions(result);
      })
      .catch((error) => {
        if (active) {
          setPermissionError(
            getErrorMessage(error)
          );
        }
      })
      .finally(() => {
        if (active) setPermissionLoading(false);
      });

    return () => {
      active = false;
    };
  }, [documentId]);

  function changeDocument(event) {
    const nextDocumentId = event.target.value;

    setDocumentId(nextDocumentId);
    setPermissions([]);
    setUserId("");
    setPermissionError("");
    setPermissionLoading(Boolean(nextDocumentId));
  }

  async function grant() {
    if (!documentId || !userId) return;

    setBusy(true);

    try {
      await grantPermission(documentId, userId);

      setPermissions(
        await getPermissions(documentId)
      );

      setUserId("");

      toast.success("Document access granted");
    } catch (error) {
      toast.error(getErrorMessage(error));
    } finally {
      setBusy(false);
    }
  }

  async function revoke(targetId) {
    setBusy(true);

    try {
      await revokePermission(
        documentId,
        targetId
      );

      setPermissions(
        await getPermissions(documentId)
      );

      toast.success("Explicit permission revoked");
    } catch (error) {
      toast.error(getErrorMessage(error));
    } finally {
      setBusy(false);
    }
  }

  const selectedDocument = documents.data?.find(
    (item) => item.id === documentId
  );

  return (
    <>
      <PageHeader
        title="Access control"
        description="Manage enterprise identities and explicit document permissions."
      >
        <button
          className="btn btn-primary"
          onClick={() => setCreateOpen(true)}
        >
          <UserPlus size={18} />
          Create user
        </button>
      </PageHeader>

      <section className="panel">
        <div className="panel-heading">
          <h3>Enterprise users</h3>
          <p>Current identities and assigned roles</p>
        </div>

        {users.loading ? (
          <Loading />
        ) : users.error ? (
          <ErrorState
            message={users.error}
            retry={users.reload}
          />
        ) : (
          <div className="table-scroll">
            <table className="data-table">
              <thead>
                <tr>
                  <th>User</th>
                  <th>Role</th>
                  <th>Department</th>
                  <th>Status</th>
                </tr>
              </thead>

              <tbody>
                {(users.data || []).map((user) => (
                  <tr key={user.id}>
                    <td>
                      <div className="file-cell">
                        <div className="avatar">
                          {initials(user.full_name)}
                        </div>

                        <div>
                          <strong>{user.full_name}</strong>
                          <small>{user.email}</small>
                        </div>
                      </div>
                    </td>

                    <td>
                      <StatusBadge value={user.role} />
                    </td>

                    <td>{user.department}</td>

                    <td>
                      <StatusBadge
                        value={
                          user.is_active
                            ? "ACTIVE"
                            : "INACTIVE"
                        }
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="panel permission-panel">
        <div className="panel-heading">
          <h3>
            <ShieldCheck size={19} />
            Document permissions
          </h3>

          <p>
            Grant individual users access to specific
            enterprise documents.
          </p>
        </div>

        {documents.error && (
          <ErrorState
            message={documents.error}
            retry={documents.reload}
          />
        )}

        <div className="form-stack">
          <label>
            Select document

            <select
              value={documentId}
              disabled={busy || documents.loading}
              onChange={changeDocument}
            >
              <option value="">
                Choose a document
              </option>

              {(documents.data || []).map((item) => (
                <option
                  key={item.id}
                  value={item.id}
                >
                  {item.filename}
                </option>
              ))}
            </select>
          </label>

          {selectedDocument && (
            <>
              <div className="info-box">
                {selectedDocument.department}
                {" · "}
                {selectedDocument.visibility}
                {" · "}
                {selectedDocument.filename}
              </div>

              <div className="permission-grant">
                <label>
                  Grant access to

                  <select
                    value={userId}
                    disabled={
                      busy ||
                      permissionLoading ||
                      Boolean(permissionError)
                    }
                    onChange={(e) =>
                      setUserId(e.target.value)
                    }
                  >
                    <option value="">
                      Choose a user
                    </option>

                    {(users.data || [])
                      .filter(
                        (user) =>
                          user.is_active &&
                          user.role !== "ADMIN" &&
                          !permissions.some(
                            (permission) =>
                              permission.user_id === user.id
                          )
                      )
                      .map((user) => (
                        <option
                          key={user.id}
                          value={user.id}
                        >
                          {user.full_name}
                          {" — "}
                          {user.department}
                        </option>
                      ))}
                  </select>
                </label>

                <button
                  className="btn btn-primary"
                  disabled={
                    !userId ||
                    busy ||
                    permissionLoading ||
                    Boolean(permissionError)
                  }
                  onClick={grant}
                >
                  <Plus size={17} />
                  Grant access
                </button>
              </div>

              <h4>Explicitly authorized users</h4>

              {permissionLoading ? (
                <Loading />
              ) : permissionError ? (
                <p className="error-text">
                  {permissionError}
                </p>
              ) : !permissions.length ? (
                <EmptyState
                  title="No explicit permissions"
                  description="Default role and visibility rules still apply."
                />
              ) : (
                permissions.map((item) => (
                  <div
                    className="permission-user"
                    key={item.user_id}
                  >
                    <UserRound size={19} />

                    <div>
                      <strong>{item.full_name}</strong>
                      <small>{item.email}</small>
                    </div>

                    <button
                      className="btn btn-danger"
                      disabled={busy}
                      onClick={() =>
                        revoke(item.user_id)
                      }
                    >
                      <Trash2 size={15} />
                      Revoke
                    </button>
                  </div>
                ))
              )}

              <small className="muted">
                Revoking explicit access does not
                override access inherited through
                ownership, company visibility,
                department membership or admin roles.
              </small>
            </>
          )}
        </div>
      </section>

      {createOpen && (
        <CreateUserModal
          onClose={() => setCreateOpen(false)}
          onSuccess={() => {
            setCreateOpen(false);
            users.reload();
          }}
        />
      )}
    </>
  );
}
