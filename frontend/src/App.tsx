import { useEffect, useState } from "react";
import type { InvoiceDetail, InvoiceSummary } from "./types";

// URL where your FastAPI backend is running
// In dev mode (npm run dev), call localhost:8000; on Azure, use the same domain ("")
const API_BASE = import.meta.env.VITE_API_BASE || "http://127.0.0.1:8000";

export default function App() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [invoices, setInvoices] = useState<InvoiceSummary[]>([]);
  const [selectedDetail, setSelectedDetail] = useState<InvoiceDetail | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Fetch the list of recent invoices from FastAPI -> SQLite
  async function loadInvoices() {
    try {
      const res = await fetch(`${API_BASE}/invoices`);
      if (!res.ok) throw new Error("Could not load invoices from backend.");
      const data = await res.json();
      setInvoices(data.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Backend connection error.");
    }
  }

  // Load full details (line items & warnings) for one clicked invoice
  async function loadDetail(jobId: number) {
    const res = await fetch(`${API_BASE}/invoices/${jobId}`);
    if (res.ok) {
      const detail: InvoiceDetail = await res.json();
      setSelectedDetail(detail);
    }
  }

  // Poll FastAPI every 2 seconds until background processing finishes
  async function pollUntilDone(jobId: number) {
    for (let attempt = 0; attempt < 30; attempt++) {
      await new Promise((resolve) => setTimeout(resolve, 2000));
      const res = await fetch(`${API_BASE}/invoices/${jobId}`);
      if (!res.ok) continue;

      const detail: InvoiceDetail = await res.json();
      if (detail.status !== "queued") {
        setSelectedDetail(detail);
        await loadInvoices();
        return;
      }
    }
    setNotice("Still processing — click View in a few seconds.");
  }

  // Run once when the page opens
  useEffect(() => {
    loadInvoices();
  }, []);

  // Upload button click handler
  async function handleUpload(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedFile) return;

    setIsUploading(true);
    setError(null);
    setNotice(null);

    try {
      // FormData packages a binary file just like a browser upload form
      const formData = new FormData();
      formData.append("file", selectedFile);

      const res = await fetch(`${API_BASE}/invoices/upload`, {
        method: "POST",
        body: formData,
      });

      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Upload failed.");

      if (data.duplicate) {
        setNotice(`Duplicate detected (Job #${data.job_id}) — loaded saved result ($0 Azure cost!).`);
        await loadDetail(data.job_id);
      } else {
        setNotice(`Queued as Job #${data.job_id} — running Document Intelligence + Foundry Agent...`);
        await loadInvoices();
        await pollUntilDone(data.job_id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setIsUploading(false);
    }
  }

  // Helper to pick nice badge colors per status
  function badgeStyle(status: string): React.CSSProperties {
    const colors: Record<string, { bg: string; fg: string }> = {
      approved_ready: { bg: "#dafbe1", fg: "#116329" },
      needs_review: { bg: "#fff8c5", fg: "#9a6700" },
      queued: { bg: "#ddf4ff", fg: "#0969da" },
      failed: { bg: "#ffebe9", fg: "#cf222e" },
    };
    const c = colors[status] || { bg: "#eaeef2", fg: "#24292f" };
    return {
      backgroundColor: c.bg,
      color: c.fg,
      padding: "3px 10px",
      borderRadius: 999,
      fontSize: 12,
      fontWeight: 600,
    };
  }

  return (
    <div style={{ maxWidth: 1000, margin: "32px auto", padding: "0 20px" }}>
      <h1 style={{ marginBottom: 4 }}>Microsoft Foundry Invoice Intake v2</h1>
      <p style={{ color: "#57606a", marginTop: 0 }}>
        Document Intelligence (F0) → Foundry Portal Agent → Python Math Validation
      </p>

      {/* Upload Card */}
      <form
        onSubmit={handleUpload}
        style={{
          background: "#fff",
          border: "1px solid #d0d7de",
          borderRadius: 8,
          padding: 20,
          marginBottom: 24,
          display: "flex",
          gap: 12,
          alignItems: "center",
          flexWrap: "wrap",
        }}
      >
        <input
          type="file"
          accept=".pdf,.png,.jpg,.jpeg"
          onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
        />
        <button
          type="submit"
          disabled={!selectedFile || isUploading}
          style={{
            background: "#0969da",
            color: "#fff",
            border: "none",
            borderRadius: 6,
            padding: "8px 16px",
            cursor: !selectedFile || isUploading ? "not-allowed" : "pointer",
            opacity: !selectedFile || isUploading ? 0.6 : 1,
            fontWeight: 600,
          }}
        >
          {isUploading ? "Processing..." : "Upload & Process"}
        </button>
      </form>

      {notice && (
        <div style={{ background: "#ddf4ff", padding: 12, borderRadius: 6, marginBottom: 16 }}>
          {notice}
        </div>
      )}
      {error && (
        <div style={{ background: "#ffebe9", color: "#cf222e", padding: 12, borderRadius: 6, marginBottom: 16 }}>
          {error}
        </div>
      )}

      {/* Recent Invoices Table */}
      <div style={{ background: "#fff", border: "1px solid #d0d7de", borderRadius: 8, padding: 20, marginBottom: 24 }}>
        <h2 style={{ marginTop: 0, fontSize: 18 }}>Audit Ledger</h2>
        {invoices.length === 0 ? (
          <p style={{ color: "#57606a" }}>No invoices uploaded yet. Try uploading samples/scanned_invoice.pdf!</p>
        ) : (
          <table style={{ width: "100%", borderCollapse: "collapse", textAlign: "left" }}>
            <thead>
              <tr style={{ borderBottom: "1px solid #d0d7de" }}>
                <th style={{ padding: 8 }}>ID</th>
                <th style={{ padding: 8 }}>File</th>
                <th style={{ padding: 8 }}>Vendor</th>
                <th style={{ padding: 8 }}>Invoice #</th>
                <th style={{ padding: 8 }}>Total</th>
                <th style={{ padding: 8 }}>Status</th>
                <th style={{ padding: 8 }}>Tokens</th>
                <th style={{ padding: 8 }}>Action</th>
              </tr>
            </thead>
            <tbody>
              {invoices.map((inv) => (
                <tr key={inv.id} style={{ borderBottom: "1px solid #eaeef2" }}>
                  <td style={{ padding: 8 }}>#{inv.id}</td>
                  <td style={{ padding: 8 }}>{inv.filename}</td>
                  <td style={{ padding: 8 }}>{inv.vendor_name ?? "—"}</td>
                  <td style={{ padding: 8 }}>{inv.invoice_number ?? "—"}</td>
                  <td style={{ padding: 8 }}>{inv.total_amount !== null ? `$${inv.total_amount.toFixed(2)}` : "—"}</td>
                  <td style={{ padding: 8 }}><span style={badgeStyle(inv.status)}>{inv.status}</span></td>
                  <td style={{ padding: 8 }}>{inv.tokens_used}</td>
                  <td style={{ padding: 8 }}>
                    <button onClick={() => loadDetail(inv.id)} style={{ cursor: "pointer" }}>
                      View
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Selected Invoice Detail Inspector */}
      {selectedDetail && (
        <div style={{ background: "#fff", border: "1px solid #d0d7de", borderRadius: 8, padding: 20 }}>
          <h2 style={{ marginTop: 0, fontSize: 18 }}>
            Invoice #{selectedDetail.id} — {selectedDetail.filename}{" "}
            <span style={badgeStyle(selectedDetail.status)}>{selectedDetail.status}</span>
          </h2>

          {selectedDetail.error_message && (
            <p style={{ color: "#cf222e" }}>Error: {selectedDetail.error_message}</p>
          )}

          {selectedDetail.result && (
            <>
              {selectedDetail.result.validation.warnings.length > 0 && (
                <div style={{ background: "#fff8c5", padding: 12, borderRadius: 6, marginBottom: 16 }}>
                  <strong>Validation Warnings:</strong>
                  <ul style={{ margin: "6px 0 0 18px" }}>
                    {selectedDetail.result.validation.warnings.map((w, i) => (
                      <li key={i}>{w}</li>
                    ))}
                  </ul>
                </div>
              )}

              <p>
                <strong>Vendor:</strong> {selectedDetail.result.invoice.vendor_name} &nbsp;|&nbsp;
                <strong>Date:</strong> {selectedDetail.result.invoice.invoice_date} &nbsp;|&nbsp;
                <strong>PO:</strong> {selectedDetail.result.invoice.po_number ?? "None"}
              </p>

              <table style={{ width: "100%", borderCollapse: "collapse", textAlign: "left", marginTop: 12 }}>
                <thead>
                  <tr style={{ borderBottom: "1px solid #d0d7de" }}>
                    <th style={{ padding: 6 }}>Description</th>
                    <th style={{ padding: 6 }}>Qty</th>
                    <th style={{ padding: 6 }}>Unit Price</th>
                    <th style={{ padding: 6 }}>Line Total</th>
                  </tr>
                </thead>
                <tbody>
                  {selectedDetail.result.invoice.line_items.map((item, i) => (
                    <tr key={i} style={{ borderBottom: "1px solid #eaeef2" }}>
                      <td style={{ padding: 6 }}>{item.description}</td>
                      <td style={{ padding: 6 }}>{item.quantity}</td>
                      <td style={{ padding: 6 }}>{item.unit_price.toFixed(2)}</td>
                      <td style={{ padding: 6 }}>{item.line_total.toFixed(2)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>

              <p style={{ marginTop: 12 }}>
                <strong>Subtotal:</strong> {selectedDetail.result.invoice.subtotal.toFixed(2)} &nbsp;|&nbsp;
                <strong>Tax:</strong> {selectedDetail.result.invoice.tax_amount.toFixed(2)} &nbsp;|&nbsp;
                <strong>Total:</strong> {selectedDetail.result.invoice.total_amount.toFixed(2)}{" "}
                ({selectedDetail.result.invoice.currency})
              </p>
            </>
          )}
        </div>
      )}
    </div>
  );
}