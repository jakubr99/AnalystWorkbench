import Color from "@tiptap/extension-color";
import Highlight from "@tiptap/extension-highlight";
import Image from "@tiptap/extension-image";
import Placeholder from "@tiptap/extension-placeholder";
import Table from "@tiptap/extension-table";
import TableCell from "@tiptap/extension-table-cell";
import TableHeader from "@tiptap/extension-table-header";
import TableRow from "@tiptap/extension-table-row";
import TextStyle from "@tiptap/extension-text-style";
import Underline from "@tiptap/extension-underline";
import { EditorContent, useEditor, type Editor } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import { useRef, useState } from "react";
import { uploadImage } from "../api/hooks";

const esc = (s: string) => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);
const isHtml = (s: string) => s.trimStart().startsWith("<");

/** Zwykły tekst (starsze artefakty, import) → akapity HTML dla edytora. */
function toHtml(value: string | null | undefined) {
  if (!value) return "";
  if (isHtml(value)) return value;
  return value
    .split(/\n{2,}/)
    .map((p) => `<p>${esc(p).replace(/\n/g, "<br>")}</p>`)
    .join("");
}

/** Wyświetlanie treści: HTML (oczyszczony na serwerze) albo zwykły tekst. */
export function RichContent({ value }: { value: string | null | undefined }) {
  if (!value) return null;
  if (!isHtml(value)) return <p className="body-text">{value}</p>;
  return <div className="rich" dangerouslySetInnerHTML={{ __html: value }} />;
}

const COLORS: [string, string][] = [
  ["", "Kolor tekstu"],
  ["#dc2626", "czerwony"],
  ["#ea580c", "pomarańczowy"],
  ["#16a34a", "zielony"],
  ["#2563eb", "niebieski"],
  ["#7c3aed", "fioletowy"],
  ["#6b7280", "szary"],
];

type Props = {
  value: string | null | undefined;
  onChange: (html: string) => void;
  workspaceId?: string;
  label: string;
  placeholder?: string;
};

/** Edytor treści: formatowanie, nagłówki, listy, tabele, kolory, grafiki (wklejanie, przeciąganie, wybór pliku). */
export function RichEditor({ value, onChange, workspaceId, label, placeholder }: Props) {
  const [error, setError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);
  const editorRef = useRef<Editor | null>(null);

  const insertImages = async (files: File[]) => {
    const editor = editorRef.current;
    if (!editor || !workspaceId) return;
    setError(null);
    setUploading(true);
    try {
      for (const f of files) {
        const src = await uploadImage(workspaceId, f);
        editor.chain().focus().setImage({ src, alt: f.name }).run();
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Nie udało się wgrać grafiki.");
    } finally {
      setUploading(false);
    }
  };
  const images = (list: FileList | null | undefined) => Array.from(list ?? []).filter((f) => f.type.startsWith("image/"));

  const editor = useEditor({
    extensions: [
      StarterKit.configure({ heading: { levels: [2, 3] } }),
      Underline,
      TextStyle,
      Color,
      Highlight.configure({ multicolor: false }),
      Table.configure({ resizable: false }),
      TableRow,
      TableHeader,
      TableCell,
      Image,
      Placeholder.configure({ placeholder: placeholder ?? "" }),
    ],
    content: toHtml(value),
    editorProps: {
      attributes: { class: "rich-input", role: "textbox", "aria-multiline": "true", "aria-label": label },
      handlePaste: (_view, event) => {
        const files = images(event.clipboardData?.files);
        if (!files.length) return false;
        void insertImages(files);
        return true;
      },
      handleDrop: (_view, event) => {
        const files = images((event as DragEvent).dataTransfer?.files);
        if (!files.length) return false;
        event.preventDefault();
        void insertImages(files);
        return true;
      },
    },
    onUpdate: ({ editor: e }) => onChange(e.isEmpty ? "" : e.getHTML()),
  });
  editorRef.current = editor;
  if (!editor) return null;

  const btn = (name: string, title: string, active: boolean, run: () => void, text: React.ReactNode) => (
    <button key={name} type="button" title={title} aria-label={title} aria-pressed={active} onMouseDown={(e) => e.preventDefault()} onClick={run}>
      {text}
    </button>
  );
  const inTable = editor.isActive("table");

  return (
    <div className="rich-editor">
      <div className="rich-toolbar" role="toolbar" aria-label={`Formatowanie: ${label}`}>
        {btn("b", "Pogrubienie", editor.isActive("bold"), () => editor.chain().focus().toggleBold().run(), <b>B</b>)}
        {btn("i", "Kursywa", editor.isActive("italic"), () => editor.chain().focus().toggleItalic().run(), <i>I</i>)}
        {btn("u", "Podkreślenie", editor.isActive("underline"), () => editor.chain().focus().toggleUnderline().run(), <u>U</u>)}
        {btn("s", "Przekreślenie", editor.isActive("strike"), () => editor.chain().focus().toggleStrike().run(), <s>S</s>)}
        <select
          aria-label="Kolor tekstu"
          value={(editor.getAttributes("textStyle").color as string) ?? ""}
          onChange={(e) => (e.target.value ? editor.chain().focus().setColor(e.target.value).run() : editor.chain().focus().unsetColor().run())}
        >
          {COLORS.map(([v, l]) => (
            <option key={l} value={v}>
              {l}
            </option>
          ))}
        </select>
        {btn("mark", "Wyróżnienie", editor.isActive("highlight"), () => editor.chain().focus().toggleHighlight().run(), "▮")}
        <span className="sep" />
        {btn("h2", "Nagłówek", editor.isActive("heading", { level: 2 }), () => editor.chain().focus().toggleHeading({ level: 2 }).run(), "H2")}
        {btn("h3", "Podnagłówek", editor.isActive("heading", { level: 3 }), () => editor.chain().focus().toggleHeading({ level: 3 }).run(), "H3")}
        {btn("ul", "Lista punktowana", editor.isActive("bulletList"), () => editor.chain().focus().toggleBulletList().run(), "•")}
        {btn("ol", "Lista numerowana", editor.isActive("orderedList"), () => editor.chain().focus().toggleOrderedList().run(), "1.")}
        {btn("q", "Cytat", editor.isActive("blockquote"), () => editor.chain().focus().toggleBlockquote().run(), "❝")}
        <span className="sep" />
        {btn("table", "Wstaw tabelę", false, () => editor.chain().focus().insertTable({ rows: 3, cols: 3, withHeaderRow: true }).run(), "Tabela")}
        {inTable && btn("row", "Dodaj wiersz", false, () => editor.chain().focus().addRowAfter().run(), "+ wiersz")}
        {inTable && btn("col", "Dodaj kolumnę", false, () => editor.chain().focus().addColumnAfter().run(), "+ kolumna")}
        {inTable && btn("delrow", "Usuń wiersz", false, () => editor.chain().focus().deleteRow().run(), "− wiersz")}
        {inTable && btn("delcol", "Usuń kolumnę", false, () => editor.chain().focus().deleteColumn().run(), "− kolumna")}
        {inTable && btn("deltable", "Usuń tabelę", false, () => editor.chain().focus().deleteTable().run(), "Usuń tabelę")}
        {workspaceId && btn("img", "Wstaw grafikę", false, () => fileInput.current?.click(), uploading ? "Wgrywanie…" : "Grafika")}
        <input
          ref={fileInput}
          type="file"
          accept="image/png,image/jpeg,image/gif,image/webp"
          hidden
          aria-label="Plik grafiki"
          onChange={(e) => {
            void insertImages(images(e.target.files));
            e.target.value = "";
          }}
        />
      </div>
      <EditorContent editor={editor} />
      {error && <p className="error" style={{ margin: "4px 10px" }}>{error}</p>}
    </div>
  );
}
