
import { useState } from "react";

import {
  Activity,
  RefreshCw,
  Search,
} from "lucide-react";

import { getAuditLogs } from "../api/nexusApi";
import useApiData from "../hooks/useApiData";
import { formatDate } from "../utils/format";

import {
  PageHeader,
  Loading,
  ErrorState,
  EmptyState,
} from "../components/UI";

export default function AuditLogs() {
  const [search, setSearch] = useState("");

  const {
    data,
    loading,
    error,
    reload,
  } = useApiData(getAuditLogs);

  const filtered = (data || []).filter(
    (item) =>
      item.action
        .toLowerCase()
        .includes(search.toLowerCase())
  );

  return (
    <>
      <PageHeader
        title="Audit activity"
        description="Monitor enterprise authentication, document operations and AI requests."
      >
        <button
          className="btn btn-secondary"
          onClick={reload}
        >
          <RefreshCw size={17} />
          Refresh activity
        </button>
      </PageHeader>

      <section className="panel">
        <div className="table-toolbar">
          <div className="panel-heading">
            <h3>
              <Activity size={19} />
              Recent enterprise events
            </h3>

            <p>Latest 100 recorded audit events</p>
          </div>

          <div className="search-input">
            <Search size={17} />

            <input
              placeholder="Filter by event..."
              value={search}
              onChange={(e) =>
                setSearch(e.target.value)
              }
            />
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
          <EmptyState title="No matching events" />
        ) : (
          <div className="table-scroll">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Event</th>
                  <th>User ID</th>
                  <th>Resource ID</th>
                  <th>Details</th>
                  <th>Timestamp</th>
                </tr>
              </thead>

              <tbody>
                {filtered.map((item) => (
                  <tr key={item.id}>
                    <td>
                      <div className="event-name">
                        <span className="event-dot" />

                        {item.action.replaceAll("_", " ")}
                      </div>
                    </td>

                    <td>
                      <code title={item.user_id || ""}>
                        {item.user_id?.slice(0, 8) || "—"}
                      </code>
                    </td>

                    <td>
                      <code title={item.resource_id || ""}>
                        {item.resource_id?.slice(0, 8) || "—"}
                      </code>
                    </td>

                    <td>
                      <details className="audit-details">
                        <summary>View details</summary>

                        <pre>
                          {JSON.stringify(
                            item.details,
                            null,
                            2
                          )}
                        </pre>
                      </details>
                    </td>

                    <td>{formatDate(item.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <div className="table-footer">
          {filtered.length} events
        </div>
      </section>
    </>
  );
}
