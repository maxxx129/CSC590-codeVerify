// Convert the report's simple markdown into a formatted Word document.
// Supported: "%title", "%subtitle", "%line" (title page lines), "# " .. "### " headings,
// paragraphs, "* " bullets, "1. " numbered items, pipe tables, "[[PAGEBREAK]]",
// "[[TOC]]", "Caption: " table captions, **bold** and *italic* inline.
const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, Table, TableRow,
  TableCell, WidthType, BorderStyle, ShadingType, LevelFormat, Footer, PageNumber,
  TableOfContents, PageBreak, TabStopType, TabStopPosition, Header, ImageRun,
} = require("docx");

const FONT = "Times New Roman";
const src = fs.readFileSync(process.argv[2], "utf8").split("\n");
const out = process.argv[3];

function runs(text, base = {}) {
  const parts = [];
  const re = /(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)/g;
  let last = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > last) parts.push(new TextRun({ text: text.slice(last, m.index), font: FONT, ...base }));
    const t = m[0];
    if (t.startsWith("**")) parts.push(new TextRun({ text: t.slice(2, -2), bold: true, font: FONT, ...base }));
    else if (t.startsWith("`")) parts.push(new TextRun({ text: t.slice(1, -1), font: "Courier New", size: 20, ...base }));
    else parts.push(new TextRun({ text: t.slice(1, -1), italics: true, font: FONT, ...base }));
    last = re.lastIndex;
  }
  if (last < text.length) parts.push(new TextRun({ text: text.slice(last), font: FONT, ...base }));
  return parts;
}

const CONTENT_W = 9360; // 6.5 inches in DXA
const border = { style: BorderStyle.SINGLE, size: 4, color: "808080" };
const borders = { top: border, bottom: border, left: border, right: border };

function table(rows) {
  const cells = rows.map((r) => r.replace(/^\|/, "").replace(/\|$/, "").split("|").map((c) => c.trim()));
  const header = cells[0];
  const align = cells[1].map((c) => (c.endsWith(":") ? AlignmentType.RIGHT : AlignmentType.LEFT));
  const body = cells.slice(2);
  const n = header.length;
  // column widths follow the longest content in each column
  const plain = (c) => (c || "").replace(/[*`]/g, "");
  const weight = header.map((h, k) => Math.min(60, Math.max(8,
    Math.ceil(plain(h).length / 1.6), ...body.map((r) => plain(r[k]).length))));
  const tot = weight.reduce((a, b) => a + b, 0);
  const widths = weight.map((w) => Math.floor(CONTENT_W * w / tot));
  widths[n - 1] += CONTENT_W - widths.reduce((a, b) => a + b, 0);
  const mk = (row, isHead) => new TableRow({
    tableHeader: isHead,
    children: row.map((c, i) => new TableCell({
      borders, width: { size: widths[i], type: WidthType.DXA },
      shading: isHead ? { fill: "E7E6E6", type: ShadingType.CLEAR, color: "auto" } : undefined,
      margins: { top: 40, bottom: 40, left: 90, right: 90 },
      children: [new Paragraph({
        alignment: isHead ? AlignmentType.LEFT : align[i] || AlignmentType.LEFT,
        spacing: { before: 0, after: 0, line: 240 },
        children: runs(c, { size: 20, bold: isHead || undefined }),
      })],
    })),
  });
  return new Table({
    width: { size: CONTENT_W, type: WidthType.DXA }, columnWidths: widths,
    rows: [mk(header, true), ...body.map((r) => mk(r, false))],
  });
}

const front = [];
let children = front;
const main = [];
let numberInstance = 1;
let i = 0, para = [];
const flush = () => {
  if (!para.length) return;
  children.push(new Paragraph({
    alignment: AlignmentType.JUSTIFIED, spacing: { after: 160, line: 360 },
    children: runs(para.join(" ")),
  }));
  para = [];
};

while (i < src.length) {
  const line = src[i];
  const t = line.trim();
  if (!t) { flush(); i++; continue; }
  if (t.startsWith("%title ")) { flush(); children.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 2400, after: 360 }, children: runs(t.slice(7), { size: 36, bold: true }) })); i++; continue; }
  if (t.startsWith("%subtitle ")) { flush(); children.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 600 }, children: runs(t.slice(10), { size: 26, italics: true }) })); i++; continue; }
  if (t === "%line") { flush(); children.push(new Paragraph({ spacing: { after: 120 }, children: [] })); i++; continue; }
  if (t.startsWith("%line ")) { flush(); children.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 120 }, children: runs(t.slice(6), { size: 24 }) })); i++; continue; }
  if (t === "[[SECTION]]") { flush(); children = main; i++; continue; }
  if (t === "[[PAGEBREAK]]") { flush(); children.push(new Paragraph({ children: [new PageBreak()] })); i++; continue; }
  if (t === "[[TOC]]") {
    // static contents with page numbers from a previous render (toc.json), so it
    // shows correctly in every viewer without a field update
    flush();
    children.push(new Paragraph({ spacing: { after: 240 }, children: runs("Contents", { size: 32, bold: true }) }));
    const heads = src.slice(i + 1).map((l) => l.trim().match(/^(#{1,2}) (.*)$/)).filter(Boolean);
    let pages = {};
    try { pages = JSON.parse(fs.readFileSync(out + ".toc.json", "utf8")); } catch (e) { /* first pass */ }
    for (const m of heads) {
      const lvl = m[1].length;
      children.push(new Paragraph({
        spacing: { before: lvl === 1 ? 60 : 0, after: 0, line: 260 }, indent: { left: lvl === 1 ? 0 : 400 },
        tabStops: [{ type: TabStopType.RIGHT, position: TabStopPosition.MAX, leader: "dot" }],
        children: [
          ...runs(m[2].replace(/\*/g, ""), { bold: lvl === 1 || undefined, size: lvl === 1 ? 22 : 21 }),
          new TextRun({ text: "\t" + String(pages[m[2]] || "0"), font: FONT, size: lvl === 1 ? 22 : 21 }),
        ],
      }));
    }
    i++; continue;
  }
  const h = t.match(/^(#{1,3}) (.*)$/);
  if (h) {
    flush();
    const lvl = [HeadingLevel.HEADING_1, HeadingLevel.HEADING_2, HeadingLevel.HEADING_3][h[1].length - 1];
    children.push(new Paragraph({ heading: lvl, children: runs(h[2]) }));
    i++; continue;
  }
  if (t.startsWith("[[IMAGE ")) {
    flush();
    const [p, w] = t.slice(8, -2).split("|");
    const buf = fs.readFileSync(p.trim());
    const pw = buf.readUInt32BE(16), ph = buf.readUInt32BE(20);
    const wpx = Math.round(parseFloat(w || "6") * 96), hpx = Math.round(wpx * ph / pw);
    children.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 160, after: 60 }, keepNext: true,
      children: [new ImageRun({ type: "png", data: buf, transformation: { width: wpx, height: hpx },
        altText: { title: "Figure", description: "Figure", name: "figure" } })] }));
    i++; continue;
  }
  if (t.startsWith("```")) {
    flush(); i++;
    const code = [];
    while (i < src.length && !src[i].trim().startsWith("```")) code.push(src[i]), i++;
    i++;
    code.forEach((cl, k) => children.push(new Paragraph({
      shading: { type: ShadingType.CLEAR, fill: "F2F2F2", color: "auto" },
      spacing: { before: k === 0 ? 120 : 0, after: k === code.length - 1 ? 200 : 0, line: 240 },
      indent: { left: 240, right: 240 }, keepNext: k < code.length - 1, keepLines: true,
      children: [new TextRun({ text: cl.replace(/\t/g, "    ") || " ", font: "Courier New", size: 18 })],
    })));
    continue;
  }
  if (t.startsWith("Figure: ")) {
    flush();
    children.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 40, after: 240 }, children: runs(t.slice(8), { size: 22, italics: true }) }));
    i++; continue;
  }
  if (t.startsWith("Caption: ")) {
    flush();
    children.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 200, after: 80 }, keepNext: true, children: runs(t.slice(9), { size: 22, bold: true }) }));
    i++; continue;
  }
  if (t.startsWith("|")) {
    flush();
    const rows = [];
    while (i < src.length && src[i].trim().startsWith("|")) rows.push(src[i].trim()), i++;
    children.push(table(rows));
    children.push(new Paragraph({ spacing: { after: 120 }, children: [] }));
    continue;
  }
  const b = t.match(/^\* (.*)$/);
  const nmb = t.match(/^\d+\. (.*)$/);
  if (b || nmb) {
    flush();
    children.push(new Paragraph({
      numbering: { reference: b ? "bullets" : "numbers", level: 0, instance: b ? 0 : numberInstance },
      alignment: AlignmentType.JUSTIFIED, spacing: { after: 80, line: 320 },
      children: runs((b || nmb)[1]),
    }));
    // a new numbered list starts after any non numbered line
    const next = (src[i + 1] || "").trim();
    if (nmb && !/^\d+\. /.test(next)) numberInstance++;
    i++; continue;
  }
  para.push(t); i++;
}
flush();

const HEADER_LEFT = "Max Christian";
const HEADER_RIGHT = "CSC 590";
const pageProps = { page: { size: { width: 12240, height: 15840 },
  margin: { top: 1440, right: 1440, bottom: 1440, left: 1440, header: 720 } } };
const footer = () => new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
  children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 20 })] })] });
const doc = new Document({
  creator: "Max Christian",
  title: "CodeVerify: Locating Bugs in AI Generated Code",
  features: { updateFields: true },
  styles: {
    default: { document: { run: { font: FONT, size: 24 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 32, bold: true }, paragraph: { spacing: { before: 360, after: 180 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 27, bold: true }, paragraph: { spacing: { before: 240, after: 120 }, keepNext: true, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 24, bold: true, italics: true }, paragraph: { spacing: { before: 200, after: 100 }, keepNext: true, outlineLevel: 2 } },
    ],
  },
  numbering: {
    config: [
      { reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
      { reference: "numbers", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
    ],
  },
  sections: [
    { properties: pageProps, footers: { default: footer() }, children: front },
    { properties: pageProps, footers: { default: footer() },
      headers: { default: new Header({ children: [new Paragraph({
        tabStops: [{ type: TabStopType.RIGHT, position: TabStopPosition.MAX }],
        border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: "808080", space: 4 } },
        children: [
          new TextRun({ text: HEADER_LEFT, font: FONT, size: 20 }),
          new TextRun({ text: "\t" + HEADER_RIGHT, font: FONT, size: 20 }),
        ] })] }) },
      children: main },
  ],
});
Packer.toBuffer(doc).then((buf) => { fs.writeFileSync(out, buf); console.log("wrote", out); });
