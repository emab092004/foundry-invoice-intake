// Mirror of our Python schemas.py + api.py responses

export interface LineItem {
    description: string;
    quantity: number;
    unit_price: number;
    line_total: number;
  }
  
  export interface InvoiceData {
    vendor_name: string;
    invoice_number: string;
    invoice_date: string;
    po_number: string | null;
    currency: string;
    line_items: LineItem[];
    subtotal: number;
    tax_amount: number;
    total_amount: number;
  }
  
  export interface ValidationReport {
    is_valid: boolean;
    warnings: string[];
  }
  
  export interface InvoiceSummary {
    id: number;
    filename: string;
    status: string;
    vendor_name: string | null;
    invoice_number: string | null;
    total_amount: number | null;
    tokens_used: number;
    created_at: string;
  }
  
  export interface InvoiceDetail extends InvoiceSummary {
    error_message: string | null;
    result?: {
      status: string;
      invoice: InvoiceData;
      validation: ValidationReport;
      tokens_used: number;
    };
  }