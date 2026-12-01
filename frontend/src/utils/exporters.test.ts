import { describe, expect, it } from "vitest";

import enDashboard from "@locales/en/dashboard.json";
import heDashboard from "@locales/he/dashboard.json";
import ruDashboard from "@locales/ru/dashboard.json";
import { markdownToPdfContent, sanitizeExcelCell } from "@/utils/exporters";
import { safeRenderMarkdown } from "@/utils/safeHtml";

describe("Excel DDE / Formula Injection Guard", () => {
  it("prefixes formula injection payloads cleanly", () => {
    expect(sanitizeExcelCell("=CMD|' /C calc'!A0")).toBe("'=CMD|' /C calc'!A0");
    expect(sanitizeExcelCell(" =SUM(A1:A2)")).toBe("' =SUM(A1:A2)");
    expect(sanitizeExcelCell("\n=1+1")).toBe("'\n=1+1");
    expect(sanitizeExcelCell("+SUM(A1:A2)")).toBe("'+SUM(A1:A2)");
    expect(sanitizeExcelCell("-100")).toBe("'-100");
    expect(sanitizeExcelCell("@SUM(1+1)")).toBe("'@SUM(1+1)");
    expect(sanitizeExcelCell("Normal vendor")).toBe("Normal vendor");
    expect(sanitizeExcelCell(1500)).toBe(1500);
  });
});

describe("Multilingual Dictionary Defaults (EN / RU / HE)", () => {
  it("provides English default labels and parity in Russian and Hebrew", () => {
    expect(enDashboard.toolbar.noDataOption).toContain("No Data Mode");
    expect(ruDashboard.toolbar.noDataOption).toContain("Режим без данных");
    expect(heDashboard.toolbar.noDataOption).toContain("מצב ללא נתונים");
    expect(Object.keys(enDashboard.companies)).toEqual(Object.keys(ruDashboard.companies));
    expect(Object.keys(enDashboard.companies)).toEqual(Object.keys(heDashboard.companies));
  });
});

describe("Sanitizer API / DOMPurify Fallback", () => {
  it("strips dangerous script tags and inline event handlers", async () => {
    const container = document.createElement("div");
    await safeRenderMarkdown(
      container,
      '### Audit Report\n<script>alert("xss")</script><img src=x onerror="alert(1)">Safe line'
    );
    expect(container.querySelector("script")).toBeNull();
    expect(container.innerHTML).not.toContain("onerror");
    expect(container.textContent).toContain("Audit Report");
    expect(container.textContent).toContain("Safe line");
  });
});

describe("Markdown to pdfmake AST converter", () => {
  it("converts headings, bold inline runs, bullet lists, and numbered lists without raw markdown", () => {
    const sample = [
      "### 1. Executive Summary",
      "* **Revenue**: $185,000 USD.",
      "* Healthy liquidity runway.",
      "",
      "### 5. Top 3 Executive Priorities",
      "1. File Form 1099-NEC for contractors.",
      "2. Review S-Corp reasonable compensation."
    ].join("\n");

    const blocks = markdownToPdfContent(sample);
    const serialized = JSON.stringify(blocks);

    expect(serialized).not.toContain("###");
    expect(serialized).not.toContain("**");
    expect(blocks.length).toBeGreaterThanOrEqual(4);
    expect(blocks[0]).toMatchObject({ bold: true, fontSize: 11.5 });
    expect(blocks[1]).toHaveProperty("ul");
    expect(blocks[3]).toHaveProperty("ol");
  });
});
