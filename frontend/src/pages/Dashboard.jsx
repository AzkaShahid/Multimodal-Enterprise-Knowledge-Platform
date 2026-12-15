
import { Link } from "react-router-dom";

import {
  Files,
  Database,
  MessagesSquare,
  BrainCircuit,
  ArrowUpRight,
  RefreshCw,
  Clock3,
} from "lucide-react";

import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  PieChart,
  Pie,
  Cell,
  Legend,
} from "recharts";

import { getOverview } from "../api/nexusApi";
import useApiData from "../hooks/useApiData";
import { useAuth } from "../context/AuthContext";
import { chartData } from "../utils/format";

import {
  PageHeader,
  MetricCard,
  Loading,
  ErrorState,
  EmptyState,
} from "../components/UI";

const COLORS = [
  "#6256bd",
  "#159c90",
  "#d6a04b",
  "#6588c6",
  "#b38abf",
  "#91a3b5",
];

export default function Dashboard() {
  const { user } = useAuth();

  const {
    data,
    loading,
    error,
    reload,
  } = useApiData(getOverview);

  if (loading) return <Loading />;

  if (error) {
    return (
      <ErrorState
        message={error}
        retry={reload}
      />
    );
  }

  const departments = chartData(
    data.department_distribution
  );

  const formats = chartData(
    data.file_type_distribution
  );

  const statuses = chartData(
    data.response_status_distribution
  );

  return (
    <>
      <PageHeader
        title="Knowledge overview"
        description={`Welcome, ${user.full_name}. Here is your accessible enterprise knowledge.`}
      >
        <button
          className="btn btn-secondary"
          onClick={reload}
        >
          <RefreshCw size={16} />
          Refresh
        </button>
      </PageHeader>

      <div className="metrics-grid">
        <MetricCard
          title="Accessible documents"
          value={data.total_documents}
          icon={Files}
          tone="purple"
          description="Authorized knowledge"
        />

        <MetricCard
          title="Indexed chunks"
          value={data.indexed_chunks}
          icon={Database}
          tone="teal"
          description="Searchable content"
        />

        <MetricCard
          title="AI responses"
          value={data.total_ai_responses}
          icon={BrainCircuit}
          tone="amber"
          description="Accessible responses"
        />

        <MetricCard
          title="Conversations"
          value={data.total_conversations}
          icon={MessagesSquare}
          tone="blue"
          description="Your chat sessions"
        />
      </div>

      <div className="dashboard-charts">
        <section className="panel">
          <div className="panel-heading">
            <h3>Knowledge by department</h3>
            <p>Assigned document departments</p>
          </div>

          {departments.length ? (
            <ResponsiveContainer
              width="100%"
              height={245}
            >
              <BarChart data={departments}>
                <CartesianGrid
                  strokeDasharray="3 3"
                  vertical={false}
                  stroke="#ececf2"
                />

                <XAxis
                  dataKey="name"
                  tick={{ fontSize: 11 }}
                  axisLine={false}
                  tickLine={false}
                />

                <YAxis
                  allowDecimals={false}
                  axisLine={false}
                  tickLine={false}
                  tick={{ fontSize: 11 }}
                />

                <Tooltip />

                <Bar
                  dataKey="value"
                  name="Documents"
                  fill="#6256bd"
                  radius={[5, 5, 0, 0]}
                  maxBarSize={42}
                />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <EmptyState title="No documents" />
          )}
        </section>

        <section className="panel">
          <div className="panel-heading">
            <h3>Document formats</h3>
            <p>Multimodal knowledge sources</p>
          </div>

          {formats.length ? (
            <ResponsiveContainer
              width="100%"
              height={245}
            >
              <PieChart>
                <Pie
                  data={formats}
                  dataKey="value"
                  nameKey="name"
                  innerRadius={52}
                  outerRadius={83}
                  paddingAngle={3}
                >
                  {formats.map((item, index) => (
                    <Cell
                      key={item.name}
                      fill={
                        COLORS[index % COLORS.length]
                      }
                    />
                  ))}
                </Pie>

                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <EmptyState title="No indexed formats" />
          )}
        </section>
      </div>

      <div className="dashboard-charts">
        <section className="panel">
          <div className="panel-heading">
            <h3>AI response outcomes</h3>
            <p>Evidence-grounded response status</p>
          </div>

          {statuses.length ? (
            <div className="outcome-list">
              {statuses.map((item, index) => (
                <div
                  className="outcome-row"
                  key={item.name}
                >
                  <div className="outcome-label">
                    <span>
                      {item.name.replaceAll("_", " ")}
                    </span>

                    <strong>{item.value}</strong>
                  </div>

                  <div className="progress-track">
                    <div
                      style={{
                        width: `${
                          item.value /
                          data.total_ai_responses *
                          100
                        }%`,
                        background:
                          COLORS[index % COLORS.length],
                      }}
                    />
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState
              title="No AI responses yet"
              description="Start a conversation to generate analytics."
            />
          )}
        </section>

        <section className="panel performance-panel">
          <div className="panel-heading">
            <h3>Inference performance</h3>
            <p>Average total response duration</p>
          </div>

          <Clock3 size={28} />

          <h2>
            {data.total_ai_responses
              ? `${data.average_response_seconds.toFixed(1)}s`
              : "—"}
          </h2>

          <p>Measured from actual AI requests</p>

          <span className="muted">
            Local model inference
          </span>
        </section>
      </div>

      <section className="assistant-banner">
        <div>
          <span className="eyebrow">
            INTELLIGENT RETRIEVAL
          </span>

          <h3>Ask your enterprise knowledge</h3>

          <p>
            Explore documents and policies with
            evidence-grounded AI responses.
          </p>
        </div>

        <Link
          to="/assistant"
          className="btn btn-primary"
        >
          Open AI Assistant
          <ArrowUpRight size={17} />
        </Link>
      </section>
    </>
  );
}
