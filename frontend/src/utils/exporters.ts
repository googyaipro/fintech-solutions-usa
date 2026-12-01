import { marked, type Token, type Tokens } from "marked";
import type {
  Content,
  ContentCanvas,
  ContentOrderedList,
  ContentTable,
  ContentText,
  ContentUnorderedList,
  TDocumentDefinitions
} from "pdfmake/interfaces";
import * as XLSX from "xlsx";
import type { AnomalyItem, FinancialSummary, SupportedLocale } from "@/types/fintech";

const FORMULA_PREFIX_RE = /^[=+\-@\t\r]/;
const EMOJI_STRIP_RE = /(?:\p{Extended_Pictographic}|\uFE0F|\u200D)/gu;
const SAFE_HTTP_URL_RE = /^https?:\/\//i;

interface InlineStyle {
  bold?: boolean;
  italics?: boolean;
  decoration?: "lineThrough" | "underline";
  color?: string;
  background?: string;
  link?: string;
}

function cleanPdfText(value: string): string {
  return value.replace(EMOJI_STRIP_RE, "");
}

function convertInlineTokens(tokens: Token[] | undefined, style: InlineStyle = {}): ContentText[] {
  if (!tokens || tokens.length === 0) return [];
  const runs: ContentText[] = [];

  for (const token of tokens) {
    switch (token.type) {
      case "strong": {
        const strongTok = token as Tokens.Strong;
        runs.push(...convertInlineTokens(strongTok.tokens, { ...style, bold: true }));
        break;
      }
      case "em": {
        const emTok = token as Tokens.Em;
        runs.push(...convertInlineTokens(emTok.tokens, { ...style, italics: true }));
        break;
      }
      case "del": {
        const delTok = token as Tokens.Del;
        runs.push(
          ...convertInlineTokens(delTok.tokens, { ...style, decoration: "lineThrough" })
        );
        break;
      }
      case "codespan": {
        const codeTok = token as Tokens.Codespan;
        runs.push({
          text: cleanPdfText(codeTok.text),
          ...style,
          background: "#f1f5f9",
          color: "#0f172a"
        });
        break;
      }
      case "link": {
        const linkTok = token as Tokens.Link;
        const safeHref = SAFE_HTTP_URL_RE.test(linkTok.href) ? linkTok.href : undefined;
        const linkStyle: InlineStyle = safeHref
          ? { ...style, color: "#2563eb", decoration: "underline", link: safeHref }
          : style;
        if (linkTok.tokens?.length) {
          runs.push(...convertInlineTokens(linkTok.tokens, linkStyle));
        } else {
          runs.push({ text: cleanPdfText(linkTok.text), ...linkStyle });
        }
        break;
      }
      case "br": {
        runs.push({ text: "\n" });
        break;
      }
      case "escape": {
        const escTok = token as Tokens.Escape;
        runs.push({ text: cleanPdfText(escTok.text), ...style });
        break;
      }
      case "text": {
        const textTok = token as Tokens.Text;
        if (textTok.tokens?.length) {
          runs.push(...convertInlineTokens(textTok.tokens, style));
        } else {
          runs.push({ text: cleanPdfText(textTok.text), ...style });
        }
        break;
      }
      default: {
        const fallback = "text" in token && typeof token.text === "string" ? token.text : token.raw;
        const cleaned = cleanPdfText(fallback);
        if (cleaned) {
          runs.push({ text: cleaned, ...style });
        }
      }
    }
  }

  return runs;
}

function inlineTextOrFallback(
  tokens: Token[] | undefined,
  fallbackText: string,
  style: InlineStyle = {}
): ContentText[] {
  const runs = convertInlineTokens(tokens, style);
  if (runs.length > 0) return runs;
  const cleaned = cleanPdfText(fallbackText).trim();
  return cleaned ? [{ text: cleaned, ...style }] : [];
}

function convertListItem(item: Tokens.ListItem): Content {
  const blocks: Content[] = [];
  for (const child of item.tokens) {
    if (child.type === "text" || child.type === "paragraph") {
      const textChild = child as Tokens.Text | Tokens.Paragraph;
      const runs = inlineTextOrFallback(textChild.tokens, textChild.text);
      if (runs.length > 0) {
        blocks.push({
          text: runs,
          fontSize: 10,
          lineHeight: 1.35,
          color: "#1e293b",
          margin: [0, 0, 0, 3]
        });
      }
    } else if (child.type === "list") {
      blocks.push(convertListToken(child as Tokens.List));
    }
  }
  if (blocks.length === 1) return blocks[0];
  if (blocks.length > 1) return { stack: blocks };
  return { text: cleanPdfText(item.text), fontSize: 10, color: "#1e293b" };
}

function convertListToken(listTok: Tokens.List): ContentOrderedList | ContentUnorderedList {
  const items = listTok.items.map(convertListItem);
  if (listTok.ordered) {
    const startNum = typeof listTok.start === "number" ? listTok.start : 1;
    return {
      ol: items,
      ...(startNum !== 1 ? { start: startNum } : {}),
      fontSize: 10,
      color: "#1e293b",
      margin: [4, 2, 0, 8]
    };
  }
  return {
    ul: items,
    fontSize: 10,
    color: "#1e293b",
    margin: [4, 2, 0, 8]
  };
}

/**
 * Convert sanitized CFO Markdown into structured pdfmake Content nodes
 * (headings, styled bold/italic inline runs, bullet/numbered lists, tables).
 */
export function markdownToPdfContent(markdown: string): Content[] {
  const normalized = cleanPdfText(markdown).trim();
  if (!normalized) return [];

  const tokens = marked.lexer(normalized);
  const content: Content[] = [];

  for (const token of tokens) {
    switch (token.type) {
      case "space":
        break;
      case "heading": {
        const headingTok = token as Tokens.Heading;
        const sizeMap: Record<number, number> = { 1: 14, 2: 12.5, 3: 11.5 };
        const fontSize = sizeMap[headingTok.depth] ?? 10.5;
        content.push({
          text: inlineTextOrFallback(headingTok.tokens, headingTok.text, {
            bold: true,
            color: "#0f172a"
          }),
          fontSize,
          bold: true,
          color: "#0f172a",
          margin: [0, headingTok.depth <= 2 ? 12 : 9, 0, 4]
        });
        break;
      }
      case "paragraph": {
        const paraTok = token as Tokens.Paragraph;
        const runs = inlineTextOrFallback(paraTok.tokens, paraTok.text);
        if (runs.length > 0) {
          content.push({
            text: runs,
            fontSize: 10,
            lineHeight: 1.38,
            color: "#1e293b",
            margin: [0, 0, 0, 6]
          });
        }
        break;
      }
      case "list": {
        content.push(convertListToken(token as Tokens.List));
        break;
      }
      case "blockquote": {
        const quoteTok = token as Tokens.Blockquote;
        const inner = markdownToPdfContent(quoteTok.text);
        const quoteBlock: ContentTable = {
          table: {
            widths: ["*"],
            body: [[{ stack: inner.length > 0 ? inner : [{ text: cleanPdfText(quoteTok.text) }] }]]
          },
          layout: {
            hLineWidth: () => 0,
            vLineWidth: (i: number) => (i === 0 ? 2.5 : 0),
            vLineColor: () => "#6366f1",
            paddingLeft: () => 8,
            paddingRight: () => 4,
            paddingTop: () => 3,
            paddingBottom: () => 3
          },
          margin: [2, 2, 0, 8]
        };
        content.push(quoteBlock);
        break;
      }
      case "code": {
        const codeTok = token as Tokens.Code;
        content.push({
          text: cleanPdfText(codeTok.text),
          fontSize: 9,
          color: "#0f172a",
          margin: [8, 2, 8, 8]
        });
        break;
      }
      case "hr": {
        const rule: ContentCanvas = {
          canvas: [
            { type: "line", x1: 0, y1: 0, x2: 515, y2: 0, lineWidth: 0.75, lineColor: "#cbd5e1" }
          ],
          margin: [0, 6, 0, 8]
        };
        content.push(rule);
        break;
      }
      case "table": {
        const tableTok = token as Tokens.Table;
        const headerRow = tableTok.header.map((cell) => ({
          text: inlineTextOrFallback(cell.tokens, cell.text, { bold: true, color: "#0f172a" }),
          fillColor: "#f1f5f9",
          fontSize: 9.5
        }));
        const dataRows = tableTok.rows.map((row) =>
          row.map((cell) => ({
            text: inlineTextOrFallback(cell.tokens, cell.text),
            fontSize: 9.5,
            color: "#1e293b"
          }))
        );
        content.push({
          table: {
            headerRows: 1,
            widths: Array(tableTok.header.length).fill("*"),
            body: [headerRow, ...dataRows]
          },
          layout: "lightHorizontalLines",
          margin: [0, 4, 0, 10]
        });
        break;
      }
      default: {
        const rawText = cleanPdfText("text" in token && typeof token.text === "string" ? token.text : token.raw).trim();
        if (rawText) {
          content.push({
            text: rawText,
            fontSize: 10,
            lineHeight: 1.35,
            color: "#1e293b",
            margin: [0, 0, 0, 6]
          });
        }
      }
    }
  }

  return content;
}

export function sanitizeExcelCell(val: unknown): string | number {
  if (val === null || val === undefined) return "";
  if (typeof val === "number") return Number.isFinite(val) ? val : 0;
  const text = String(val);
  const trimmed = text.trimStart();
  return FORMULA_PREFIX_RE.test(text) || FORMULA_PREFIX_RE.test(trimmed) ? `'${text}` : text;
}

export function exportAnomaliesToExcel(
  companyName: string,
  period: string,
  summary: FinancialSummary,
  anomalies: AnomalyItem[],
  locale: SupportedLocale
): void {
  const wb = XLSX.utils.book_new();
  const headers =
    locale === "he"
      ? ["מזהה תנועה", "תאריך", "קטגוריה", "סכום (USD)", "סיבה"]
      : locale === "ru"
        ? ["ID транзакции", "Дата", "Категория", "Сумма (USD)", "Причина"]
        : ["Transaction ID", "Date", "Category", "Amount (USD)", "Reason"];

  const rows: (string | number)[][] = [headers];
  for (const item of anomalies) {
    rows.push([
      sanitizeExcelCell(item.tx_id),
      sanitizeExcelCell(item.date),
      sanitizeExcelCell(item.category),
      Number(item.amount_usd || 0),
      sanitizeExcelCell(item.reason)
    ]);
  }

  const wsAnom = XLSX.utils.aoa_to_sheet(rows);
  const anomSheetName = locale === "he" ? "חריגות" : locale === "ru" ? "Аномалии" : "Anomalies";
  XLSX.utils.book_append_sheet(wb, wsAnom, anomSheetName);

  const summaryRows: (string | number)[][] = [
    [
      locale === "he" ? "מדד" : locale === "ru" ? "Показатель" : "Metric",
      locale === "he" ? "ערך" : locale === "ru" ? "Значение" : "Value"
    ],
    [
      locale === "he" ? "חברה" : locale === "ru" ? "Компания" : "Company",
      sanitizeExcelCell(companyName)
    ],
    [
      locale === "he" ? "תקופה" : locale === "ru" ? "Период" : "Period",
      sanitizeExcelCell(period)
    ],
    ["US State", sanitizeExcelCell(summary.tax_deduction_details.state_code)],
    ["Gross Revenue (USD)", Number(summary.gross_revenue_usd || 0)],
    ["OPEX (USD)", Number(summary.opex_usd || 0)],
    ["EBITDA (USD)", Number(summary.ebitda_usd || 0)],
    ["LLC Schedule C Tax (USD)", Number(summary.tax_llc_schedule_c_usd || 0)],
    ["S-Corp Form 1120-S Tax (USD)", Number(summary.tax_scorp_1120s_usd || 0)],
    ["C-Corp Form 1120 Tax (USD)", Number(summary.tax_ccorp_1120_usd || 0)]
  ];
  const wsSum = XLSX.utils.aoa_to_sheet(summaryRows);
  const sumSheetName =
    locale === "he" ? "סיכום P&L" : locale === "ru" ? "Сводка P&L" : "P&L Summary";
  XLSX.utils.book_append_sheet(wb, wsSum, sumSheetName);

  const safeSlug = companyName.replace(/[^a-zA-Z0-9_-]/g, "_").slice(0, 32) || "fintech_usa";
  XLSX.writeFile(wb, `${safeSlug}_us_anomalies.xlsx`);
}

export async function exportAuditReportPdf(
  companyName: string,
  period: string,
  summary: FinancialSummary,
  aiReport: string,
  locale: SupportedLocale
): Promise<void> {
  const pdfMakeModule = await import("pdfmake/build/pdfmake");
  const pdfFontsModule = await import("pdfmake/build/vfs_fonts");
  const pdfMake = pdfMakeModule.default;
  const fontsObj = pdfFontsModule.default as unknown as {
    pdfMake?: { vfs: Record<string, string> };
    vfs?: Record<string, string>;
  };
  pdfMake.vfs = fontsObj.pdfMake?.vfs ?? fontsObj.vfs ?? pdfMake.vfs;

  const title =
    locale === "he"
      ? "FinTech Solutions USA — דוח ביקורת CFO ורו״ח ארה״ב"
      : locale === "ru"
        ? "FinTech Solutions USA — Финансовое заключение US CPA & CFO"
        : "FinTech Solutions USA — Executive US CFO Audit Report";
  const fmtMoney = (val: string | number) =>
    `$${Number(val || 0).toLocaleString("en-US", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    })} USD`;

  const kpiLabels =
    locale === "he"
      ? {
          headerMetric: "מדד",
          headerValue: "סכום",
          revenue: "הכנסות ברוטו",
          opex: "הוצאות תפעול (OPEX)",
          ebitda: "EBITDA",
          netProfit: "רווח נקי"
        }
      : locale === "ru"
        ? {
            headerMetric: "Показатель",
            headerValue: "Значение",
            revenue: "Валовая выручка",
            opex: "Операционные расходы (OPEX)",
            ebitda: "EBITDA",
            netProfit: "Чистая прибыль"
          }
        : {
            headerMetric: "Metric",
            headerValue: "Amount",
            revenue: "Gross Revenue",
            opex: "OPEX",
            ebitda: "EBITDA",
            netProfit: "Net Profit"
          };

  const parsedAuditBlocks = markdownToPdfContent(aiReport);
  const fallbackNotice: Content = {
    text:
      locale === "he"
        ? "דוח ביקורת ה-AI הפיננסי טרם הופק."
        : locale === "ru"
          ? "Финансовый ИИ-аудит ещё не сформирован."
          : "Audit report pending.",
    fontSize: 10,
    italics: true,
    color: "#64748b"
  };

  const docDefinition: TDocumentDefinitions = {
    pageSize: "A4",
    pageMargins: [40, 48, 40, 48],
    footer: (currentPage, pageCount) => ({
      text: `FinTech Solutions USA CFO Platform  |  ${currentPage} / ${pageCount}`,
      alignment: "right",
      fontSize: 8,
      color: "#94a3b8",
      margin: [40, 0, 40, 20]
    }),
    content: [
      { text: title, fontSize: 16, bold: true, color: "#0f172a", margin: [0, 0, 0, 4] },
      {
        text: `${cleanPdfText(companyName)} (${summary.tax_deduction_details.state_code}) | ${cleanPdfText(period)}`,
        fontSize: 11,
        color: "#475569",
        margin: [0, 0, 0, 14]
      },
      {
        table: {
          headerRows: 1,
          widths: ["*", "auto"],
          body: [
            [
              { text: kpiLabels.headerMetric, bold: true, fillColor: "#f1f5f9", color: "#0f172a" },
              {
                text: kpiLabels.headerValue,
                bold: true,
                fillColor: "#f1f5f9",
                color: "#0f172a",
                alignment: "right"
              }
            ],
            [kpiLabels.revenue, { text: fmtMoney(summary.gross_revenue_usd), alignment: "right" }],
            [kpiLabels.opex, { text: fmtMoney(summary.opex_usd), alignment: "right" }],
            [kpiLabels.ebitda, { text: fmtMoney(summary.ebitda_usd), alignment: "right" }],
            [
              { text: kpiLabels.netProfit, bold: true },
              { text: fmtMoney(summary.net_profit_usd), bold: true, alignment: "right" }
            ]
          ]
        },
        layout: "lightHorizontalLines",
        margin: [0, 0, 0, 16]
      },
      ...(parsedAuditBlocks.length > 0 ? parsedAuditBlocks : [fallbackNotice])
    ]
  };

  pdfMake.createPdf(docDefinition).download("fintech_usa_cfo_report.pdf");
}
