
import { useState } from "react";

import {
  UploadCloud,
  FileText,
  Search,
  Download,
  Trash2,
  RefreshCw,
  LoaderCircle,
  Settings2,
} from "lucide-react";

import toast from "react-hot-toast";

import {
  getDocuments,
  getManagedDocuments,
  uploadDocument,
  deleteDocument,
  downloadDocument,
  updateDocumentAccess,
} from "../api/nexusApi";

import { getErrorMessage } from "../api/client";
import { useAuth } from "../context/AuthContext";
import useApiData from "../hooks/useApiData";

import {
  DEPARTMENTS,
  formatBytes,
  formatConfidence,
} from "../utils/format";

import {
  PageHeader,
  StatusBadge,
  Loading,
  ErrorState,
  EmptyState,
  Modal,
} from "../components/UI";

function UploadModal({ onClose, onSuccess }) {
  const { user, isAdmin } = useAuth();

  const [file, setFile] = useState(null);
  const [department, setDepartment] =
    useState(user.department);

  const [visibility, setVisibility] =
    useState("PRIVATE");

  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();

    if (!file) return;

    if (file.size > 20 * 1024 * 1024) {
      toast.error("Maximum file size is 20 MB");
      return;
    }

    setBusy(true);

    try {
      const result = await uploadDocument(
        file,
        department,
        visibility
      );

      if (result.status === "READY") {
        toast.success("Document indexed successfully");
      } else {
        toast.error(
          "Document uploaded but processing failed"
        );
      }

      onSuccess();
    } catch (error) {
      toast.error(getErrorMessage(error));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Modal
      title="Upload knowledge document"
      onClose={onClose}
      busy={busy}
    >
      <form className="form-stack" onSubmit={submit}>
        <label className="upload-zone">
          <UploadCloud size={32} />

          <strong>
            {file ? file.name : "Choose a document"}
          </strong>

          <small>
            PDF, DOCX, CSV, TXT, PNG, JPG · Max 20 MB
          </small>

          <input
            type="file"
            accept=".pdf,.docx,.csv,.txt,.png,.jpg,.jpeg"
            disabled={busy}
            onChange={(e) =>
              setFile(e.target.files?.[0] || null)
            }
            required
          />
        </label>

        <label>
          Assigned department

          <select
            value={department}
            disabled={!isAdmin || busy}
            onChange={(e) =>
              setDepartment(e.target.value)
            }
          >
            {DEPARTMENTS.map((item) => (
              <option key={item}>{item}</option>
            ))}
          </select>
        </label>

        <label>
          Document visibility

          <select
            value={visibility}
            disabled={busy}
            onChange={(e) =>
              setVisibility(e.target.value)
            }
          >
            <option value="PRIVATE">
              Private — owner and authorized users
            </option>

            <option value="DEPARTMENT">
              Department
            </option>

            {isAdmin && (
              <option value="COMPANY">
                Company-wide
              </option>
            )}
          </select>
        </label>

        <div className="info-box">
          The backend automatically extracts content,
          performs OCR when needed, classifies the
          document and generates searchable embeddings.
        </div>

        <button
          className="btn btn-primary"
          disabled={!file || busy}
        >
          {busy ? (
            <>
              <LoaderCircle
                size={18}
                className="animate-spin"
              />
              Processing document...
            </>
          ) : (
            <>
              <UploadCloud size={18} />
              Upload and index
            </>
          )}
        </button>
      </form>
    </Modal>
  );
}

function AccessModal({
  document,
  onClose,
  onSuccess,
}) {
  const { isAdmin, user } = useAuth();

  const [department, setDepartment] =
    useState(document.department);

  const [visibility, setVisibility] =
    useState(document.visibility);

  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setBusy(true);

    try {
      await updateDocumentAccess(
        document.id,
        { department, visibility }
      );

      toast.success("Document access updated");
      onSuccess();
    } catch (error) {
      toast.error(getErrorMessage(error));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Modal
      title="Document access settings"
      onClose={onClose}
      busy={busy}
    >
      <form className="form-stack" onSubmit={submit}>
        <p>{document.filename}</p>

        <label>
          Assigned department

          <select
            value={department}
            disabled={busy || !isAdmin}
            onChange={(e) =>
              setDepartment(e.target.value)
            }
          >
            {(isAdmin
              ? DEPARTMENTS
              : [user.department]
            ).map((item) => (
              <option key={item}>{item}</option>
            ))}
          </select>
        </label>

        <label>
          Visibility

          <select
            value={visibility}
            disabled={busy}
            onChange={(e) =>
              setVisibility(e.target.value)
            }
          >
            <option>PRIVATE</option>
            <option>DEPARTMENT</option>

            {isAdmin && <option>COMPANY</option>}
          </select>
        </label>

        <button
          className="btn btn-primary"
          disabled={busy}
        >
          {busy ? "Saving..." : "Save access settings"}
        </button>
      </form>
    </Modal>
  );
}

export default function Documents() {
  const { canManage } = useAuth();

  const [managed, setManaged] = useState(false);
  const [search, setSearch] = useState("");
  const [department, setDepartment] = useState("ALL");

  const [uploadOpen, setUploadOpen] =
    useState(false);

  const [editing, setEditing] = useState(null);
  const [workingId, setWorkingId] = useState(null);

  const {
    data,
    loading,
    error,
    reload,
  } = useApiData(
    managed && canManage
      ? getManagedDocuments
      : getDocuments
  );

  const filtered = (data || []).filter((item) => {
    const matchesSearch = item.filename
      .toLowerCase()
      .includes(search.toLowerCase());

    return (
      matchesSearch &&
      (
        department === "ALL" ||
        item.department === department
      )
    );
  });

  function finish() {
    setUploadOpen(false);
    setEditing(null);
    reload();
  }

  async function remove(item) {
    if (!window.confirm(
      `Delete ${item.filename} and its indexed content?`
    )) return;

    setWorkingId(item.id);

    try {
      await deleteDocument(item.id);

      toast.success("Document deleted");
      reload();
    } catch (error) {
      toast.error(getErrorMessage(error));
    } finally {
      setWorkingId(null);
    }
  }

  async function download(item) {
    setWorkingId(item.id);

    try {
      await downloadDocument(
        item.id,
        item.filename
      );
    } catch (error) {
      toast.error(getErrorMessage(error));
    } finally {
      setWorkingId(null);
    }
  }

  return (
    <>
      <PageHeader
        title="Knowledge documents"
        description="Manage multimodal files, classification and indexed enterprise knowledge."
      >
        <button
          className="btn btn-secondary"
          onClick={reload}
        >
          <RefreshCw size={16} />
          Refresh
        </button>

        {canManage && (
          <button
            className="btn btn-primary"
            onClick={() => setUploadOpen(true)}
          >
            <UploadCloud size={18} />
            Upload document
          </button>
        )}
      </PageHeader>

      <section className="panel document-panel">
        <div className="table-toolbar">
          <div className="tabs">
            <button
              className={!managed ? "active" : ""}
              onClick={() => setManaged(false)}
            >
              Accessible documents
            </button>

            {canManage && (
              <button
                className={managed ? "active" : ""}
                onClick={() => setManaged(true)}
              >
                Managed documents
              </button>
            )}
          </div>

          <div className="table-filters">
            <div className="search-input">
              <Search size={17} />

              <input
                placeholder="Search documents..."
                value={search}
                onChange={(e) =>
                  setSearch(e.target.value)
                }
              />
            </div>

            <select
              value={department}
              onChange={(e) =>
                setDepartment(e.target.value)
              }
            >
              <option value="ALL">
                All departments
              </option>

              {DEPARTMENTS.map((item) => (
                <option key={item}>{item}</option>
              ))}
            </select>
          </div>
        </div>

        {loading ? (
          <Loading />
        ) : error ? (
          <ErrorState
            message={error}
            retry={reload}
          />
        ) : !filtered.length ? (
          <EmptyState
            title="No documents found"
            description="No accessible documents match your filters."
          />
        ) : (
          <div className="table-scroll">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Document</th>
                  <th>Department</th>
                  <th>ML prediction</th>
                  <th>Visibility</th>
                  <th>Status</th>
                  <th>Chunks</th>
                  <th>Actions</th>
                </tr>
              </thead>

              <tbody>
                {filtered.map((item) => (
                  <tr key={item.id}>
                    <td>
                      <div className="file-cell">
                        <div className="file-icon">
                          <FileText size={20} />
                        </div>

                        <div>
                          <strong>{item.filename}</strong>

                          <small>
                            {item.file_type.toUpperCase()}
                            {" · "}
                            {formatBytes(item.file_size)}
                          </small>

                          {item.error && (
                            <small className="error-text">
                              {item.error}
                            </small>
                          )}
                        </div>
                      </div>
                    </td>

                    <td>{item.department}</td>

                    <td>
                      <strong>
                        {item.predicted_department || "—"}
                      </strong>

                      <small>
                        {formatConfidence(
                          item.classification_confidence
                        )}
                      </small>
                    </td>

                    <td>
                      <StatusBadge
                        value={item.visibility}
                      />
                    </td>

                    <td>
                      <StatusBadge value={item.status} />
                    </td>

                    <td>{item.chunk_count}</td>

                    <td>
                      <div className="row-actions">
                        {item.status === "READY" && (
                          <button
                            className="icon-btn"
                            title="Download"
                            disabled={workingId === item.id}
                            onClick={() => download(item)}
                          >
                            <Download size={17} />
                          </button>
                        )}

                        {managed && canManage && (
                          <>
                            <button
                              className="icon-btn"
                              title="Edit access"
                              onClick={() =>
                                setEditing(item)
                              }
                            >
                              <Settings2 size={17} />
                            </button>

                            <button
                              className="icon-btn danger-text"
                              title="Delete"
                              disabled={
                                workingId === item.id
                              }
                              onClick={() => remove(item)}
                            >
                              <Trash2 size={17} />
                            </button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <div className="table-footer">
          {filtered.length} documents
        </div>
      </section>

      {uploadOpen && (
        <UploadModal
          onClose={() => setUploadOpen(false)}
          onSuccess={finish}
        />
      )}

      {editing && (
        <AccessModal
          document={editing}
          onClose={() => setEditing(null)}
          onSuccess={finish}
        />
      )}
    </>
  );
}
