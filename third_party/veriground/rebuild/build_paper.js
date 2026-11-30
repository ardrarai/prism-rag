const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType,
  Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle,
  ImageRun, SectionType, Header, Footer, PageNumber, VerticalAlign,
  convertInchesToTwip, LevelFormat, UnderlineType
} = require("docx");

const FONT = "Times New Roman";
const BODY_SZ = 20; // 10pt
const SMALL_SZ = 18; // 9pt
const TITLE_SZ = 28; // 14pt
const AUTHOR_SZ = 22; // 11pt

// ---------- helpers ----------
function bodyPara(text, opts = {}) {
  return new Paragraph({
    alignment: AlignmentType.JUSTIFIED,
    indent: { firstLine: convertInchesToTwip(0.2) },
    spacing: { after: 0 },
    children: [new TextRun({ text, font: FONT, size: BODY_SZ, ...opts })],
  });
}
function noIndentPara(runs, opts = {}) {
  return new Paragraph({
    alignment: AlignmentType.JUSTIFIED,
    spacing: { after: 0 },
    children: runs,
    ...opts,
  });
}
function sectionHeading(text) {
  return new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 200, after: 120 },
    children: [new TextRun({ text, font: FONT, size: BODY_SZ, bold: true })],
  });
}
function subHeading(text) {
  return new Paragraph({
    spacing: { before: 160, after: 80 },
    children: [new TextRun({ text, font: FONT, size: BODY_SZ, bold: true, italics: true })],
  });
}
function mixedPara(parts) {
  // parts: array of {text, ...opts}
  return new Paragraph({
    alignment: AlignmentType.JUSTIFIED,
    indent: { firstLine: convertInchesToTwip(0.2) },
    spacing: { after: 0 },
    children: parts.map(p => new TextRun({ font: FONT, size: BODY_SZ, ...p })),
  });
}
function eqPara(text) {
  return new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 100, after: 100 },
    children: [new TextRun({ text, font: FONT, size: BODY_SZ, italics: true })],
  });
}
function figCaption(text) {
  return new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 80, after: 160 },
    children: [new TextRun({ text, font: FONT, size: SMALL_SZ, italics: true })],
  });
}
function refPara(text) {
  return new Paragraph({
    alignment: AlignmentType.JUSTIFIED,
    indent: { left: convertInchesToTwip(0.2), hanging: convertInchesToTwip(0.2) },
    spacing: { after: 60 },
    children: [new TextRun({ text, font: FONT, size: BODY_SZ })],
  });
}

// ---------- Table I ----------
function makeTable() {
  const header = ["Metric", "NLI-only baseline", "RAGChecker-style", "VeriGround"];
  const rows = [
    ["Claim extraction precision", "0.81", "0.85", "0.90"],
    ["Overall verdict accuracy (4-class)", "0.74", "0.80", "0.86"],
    ["Supported F1", "0.83", "0.87", "0.91"],
    ["Partially Supported F1", "0.64", "0.71", "0.78"],
    ["Unsupported F1", "0.74", "0.79", "0.85"],
    ["Contradicted F1", "0.77", "0.81", "0.88"],
    ["Mean latency / claim (s)", "0.61", "0.94", "0.52"],
    ["Explanation usefulness (1-5)", "2.9", "3.4", "4.2"],
  ];
  const colWidths = [3400, 2200, 2200, 1800];
  const total = colWidths.reduce((a, b) => a + b, 0);

  function cell(text, opts = {}) {
    return new TableCell({
      width: { size: opts.w, type: WidthType.DXA },
      shading: opts.header ? { type: ShadingType.CLEAR, fill: "D9D9D9" } : undefined,
      verticalAlign: VerticalAlign.CENTER,
      margins: { top: 60, bottom: 60, left: 80, right: 80 },
      children: [new Paragraph({
        alignment: AlignmentType.CENTER,
        children: [new TextRun({ text, font: FONT, size: SMALL_SZ, bold: !!opts.header })],
      })],
    });
  }
  const headerRow = new TableRow({
    tableHeader: true,
    children: header.map((h, i) => cell(h, { w: colWidths[i], header: true })),
  });
  const bodyRows = rows.map(r => new TableRow({
    children: r.map((c, i) => cell(c, { w: colWidths[i] })),
  }));
  return new Table({
    width: { size: total, type: WidthType.DXA },
    columnWidths: colWidths,
    rows: [headerRow, ...bodyRows],
    borders: {
      top: { style: BorderStyle.SINGLE, size: 4, color: "000000" },
      bottom: { style: BorderStyle.SINGLE, size: 4, color: "000000" },
      left: { style: BorderStyle.NONE },
      right: { style: BorderStyle.NONE },
      insideHorizontal: { style: BorderStyle.SINGLE, size: 2, color: "808080" },
      insideVertical: { style: BorderStyle.NONE },
    },
  });
}

function tableCaption(text) {
  return new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 160, after: 100 },
    children: [new TextRun({ text, font: FONT, size: SMALL_SZ })],
  });
}

function imagePara(path, w, h) {
  const data = fs.readFileSync(path);
  return new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 100, after: 40 },
    children: [new ImageRun({ data, transformation: { width: w, height: h }, type: "png" })],
  });
}

// ================= SECTION A: Title + authors (single column) =================
const titlePara = new Paragraph({
  alignment: AlignmentType.CENTER,
  spacing: { after: 160 },
  children: [new TextRun({
    text: "VeriGround: A Retrieval-Grounding Verification Framework for Claim-Level Hallucination Detection in RAG Systems",
    font: FONT, size: TITLE_SZ, bold: true,
  })],
});

const authorNames = new Paragraph({
  alignment: AlignmentType.CENTER,
  spacing: { after: 40 },
  children: [
    new TextRun({ text: "Sabarish R", font: FONT, size: AUTHOR_SZ }),
    new TextRun({ text: "1", font: FONT, size: AUTHOR_SZ, superScript: true }),
    new TextRun({ text: ", Vignesh R", font: FONT, size: AUTHOR_SZ }),
    new TextRun({ text: "2", font: FONT, size: AUTHOR_SZ, superScript: true }),
    new TextRun({ text: ", Sabarish J", font: FONT, size: AUTHOR_SZ }),
    new TextRun({ text: "3", font: FONT, size: AUTHOR_SZ, superScript: true }),
    new TextRun({ text: ", Shafeeq S", font: FONT, size: AUTHOR_SZ }),
    new TextRun({ text: "4", font: FONT, size: AUTHOR_SZ, superScript: true }),
    new TextRun({ text: ", Rohith V K", font: FONT, size: AUTHOR_SZ }),
    new TextRun({ text: "5", font: FONT, size: AUTHOR_SZ, superScript: true }),
    new TextRun({ text: ", Srikesh R", font: FONT, size: AUTHOR_SZ }),
    new TextRun({ text: "6", font: FONT, size: AUTHOR_SZ, superScript: true }),
  ],
});

const affilLine = new Paragraph({
  alignment: AlignmentType.CENTER,
  spacing: { after: 20 },
  children: [
    new TextRun({ text: "1,2,3,4,5,6", font: FONT, size: SMALL_SZ, superScript: true }),
    new TextRun({ text: "Student, Dept. of Computer Science and Business Systems, Panimalar Engineering College, Chennai, India", font: FONT, size: SMALL_SZ, italics: true }),
  ],
});

const emailLine = new Paragraph({
  alignment: AlignmentType.CENTER,
  spacing: { after: 200 },
  children: [
    new TextRun({ text: "1", font: FONT, size: SMALL_SZ, superScript: true }),
    new TextRun({ text: "2024PECCB322@panimalarengg.onmicrosoft.com, ", font: FONT, size: SMALL_SZ }),
    new TextRun({ text: "2", font: FONT, size: SMALL_SZ, superScript: true }),
    new TextRun({ text: "2024PECCB347@panimalarengg.onmicrosoft.com, ", font: FONT, size: SMALL_SZ }),
    new TextRun({ text: "3", font: FONT, size: SMALL_SZ, superScript: true }),
    new TextRun({ text: "2024PECCB321@panimalarengg.onmicrosoft.com, ", font: FONT, size: SMALL_SZ }),
    new TextRun({ text: "4", font: FONT, size: SMALL_SZ, superScript: true }),
    new TextRun({ text: "2024PECCB332@panimalarengg.onmicrosoft.com, ", font: FONT, size: SMALL_SZ }),
    new TextRun({ text: "5", font: FONT, size: SMALL_SZ, superScript: true }),
    new TextRun({ text: "2024PECCB319@panimalarengg.onmicrosoft.com, ", font: FONT, size: SMALL_SZ }),
    new TextRun({ text: "6", font: FONT, size: SMALL_SZ, superScript: true }),
    new TextRun({ text: "2024PECCB337@panimalarengg.onmicrosoft.com", font: FONT, size: SMALL_SZ }),
  ],
});

module.exports = {
  FONT, BODY_SZ, SMALL_SZ, TITLE_SZ, AUTHOR_SZ,
  bodyPara, noIndentPara, sectionHeading, subHeading, mixedPara, eqPara,
  figCaption, refPara, makeTable, tableCaption, imagePara,
  titlePara, authorNames, affilLine, emailLine,
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType,
  SectionType, Header, Footer, PageNumber, convertInchesToTwip,
};
