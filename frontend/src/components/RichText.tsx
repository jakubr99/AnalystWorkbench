import Color from "@tiptap/extension-color";
import Highlight from "@tiptap/extension-highlight";
import Image from "@tiptap/extension-image";
import Link from "@tiptap/extension-link";
import Placeholder from "@tiptap/extension-placeholder";
import Table from "@tiptap/extension-table";
import TableCell from "@tiptap/extension-table-cell";
import TableHeader from "@tiptap/extension-table-header";
import TableRow from "@tiptap/extension-table-row";
import TextStyle from "@tiptap/extension-text-style";
import Underline from "@tiptap/extension-underline";
import { EditorContent, useEditor, type Editor } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import { useEffect, useRef, useState } from "react";
import type { ArtifactSummary } from "../api/client";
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
  /** Artefakty do odwołań: wpisanie „#” podpowiada je i wstawia odnośnik (iteracja 9). */
  references?: ArtifactSummary[];
  /** Wybrano odwołanie z podpowiedzi „#” — edytor storki proponuje wtedy powiązanie. */
  onReference?: (r: ArtifactSummary) => void;
};

type RefMenu = {
  query: string;
  from: number;
  to: number;
  index: number;
  place?: { left: number; top?: number | "auto"; bottom?: number };
};
const REF_TRIGGER = /#([\p{L}\d._-]{0,30})$/u;
/** Kolejność: klucz zaczyna się od wpisanego tekstu, klucz go zawiera, potem tytuł — „#R-0” to R-01, nie NFR-01. */
const refMatches = (refs: ArtifactSummary[], q: string) => {
  const needle = q.toLowerCase();
  const rank = (r: ArtifactSummary) => {
    const key = r.key.toLowerCase();
    if (!needle || key.startsWith(needle)) return 0;
    if (key.includes(needle)) return 1;
    return r.title.toLowerCase().includes(needle) ? 2 : -1;
  };
  return refs
    .map((r, i) => ({ r, i, k: rank(r) }))
    .filter((x) => x.k >= 0)
    .sort((a, b) => a.k - b.k || a.r.key.localeCompare(b.r.key, "pl", { numeric: true }) || a.i - b.i)
    .slice(0, 8)
    .map((x) => x.r);
};

const MENU_HEIGHT = 290; // maks. wysokość listy (styles.css) z zapasem
const STICKY_BAR = 80; // przyklejony pasek „Zapisz” na dole kreatora

/** Edytor treści: formatowanie, nagłówki, listy, tabele, kolory, grafiki (wklejanie, przeciąganie, wybór pliku). */
export function RichEditor({ value, onChange, workspaceId, label, placeholder, references, onReference }: Props) {
  const [error, setError] = useState<string | null>(null);
  const [menu, setMenu] = useState<RefMenu | null>(null);
  const menuRef = useRef<RefMenu | null>(null);
  menuRef.current = menu;
  const refsRef = useRef<ArtifactSummary[]>(references ?? []);
  refsRef.current = references ?? [];
  const onReferenceRef = useRef(onReference);
  onReferenceRef.current = onReference;

  /** Czy przed kursorem jest „#fraza” — wtedy pokazujemy listę artefaktów do wstawienia. */
  const updateMenu = (e: Editor) => {
    if (!refsRef.current.length) return setMenu(null);
    const { $from, empty } = e.state.selection;
    const before = empty ? $from.parent.textBetween(0, $from.parentOffset, undefined, "\ufffc") : "";
    const m = REF_TRIGGER.exec(before);
    if (!m) return setMenu(null);
    const prev = menuRef.current;
    // Lista przy kursorze: pod nim, a gdy brak miejsca (np. nad paskiem zapisu) — nad nim.
    let place: RefMenu["place"];
    const box = wrapRef.current?.getBoundingClientRect();
    try {
      const c = e.view.coordsAtPos($from.pos);
      if (box) {
        const left = Math.max(0, Math.min(c.left - box.left, box.width - 320));
        place =
          window.innerHeight - c.bottom - STICKY_BAR < MENU_HEIGHT && c.top > MENU_HEIGHT
            ? { left, top: "auto", bottom: box.bottom - c.top + 4 }
            : { left, top: c.bottom - box.top + 4 };
      }
    } catch {
      place = undefined;
    }
    setMenu({ query: m[1], from: $from.pos - m[0].length, to: $from.pos, index: prev && prev.query === m[1] ? prev.index : 0, place });
  };
  const pickRef = (r: ArtifactSummary) => {
    const editor = editorRef.current;
    const m = menuRef.current;
    if (!editor || !m) return;
    editor
      .chain()
      .focus()
      .deleteRange({ from: m.from, to: m.to })
      .insertContent([
        { type: "text", text: r.key, marks: [{ type: "link", attrs: { href: `?a=${r.id}` } }] },
        { type: "text", text: " " },
      ])
      .unsetMark("link")
      .run();
    setMenu(null);
    onReferenceRef.current?.(r);
  };
  const [uploading, setUploading] = useState(false);
  const wrapRef = useRef<HTMLDivElement>(null);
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
      Link.configure({ openOnClick: false, autolink: false, HTMLAttributes: { target: null, rel: null } }),
      Placeholder.configure({ placeholder: placeholder ?? "" }),
    ],
    content: toHtml(value),
    editorProps: {
      attributes: { class: "rich-input", role: "textbox", "aria-multiline": "true", "aria-label": label },
      handleKeyDown: (_view, event) => {
        const m = menuRef.current;
        if (!m) return false;
        const items = refMatches(refsRef.current, m.query);
        if (event.key === "Escape") {
          setMenu(null);
          return true;
        }
        if (!items.length) return false;
        if (event.key === "ArrowDown" || event.key === "ArrowUp") {
          const step = event.key === "ArrowDown" ? 1 : -1;
          setMenu({ ...m, index: (m.index + step + items.length) % items.length });
          return true;
        }
        if (event.key === "Enter" || event.key === "Tab") {
          pickRef(items[Math.min(m.index, items.length - 1)]);
          return true;
        }
        return false;
      },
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
    onUpdate: ({ editor: e }) => {
      onChange(e.isEmpty ? "" : e.getHTML());
      updateMenu(e);
    },
    onSelectionUpdate: ({ editor: e }) => updateMenu(e),
    onBlur: () => setTimeout(() => setMenu(null), 150),
  });
  editorRef.current = editor;
  // Lista artefaktów bywa wczytana dopiero po wpisaniu „#…” — wtedy pokazujemy podpowiedzi bez czekania na kolejny znak.
  useEffect(() => {
    if (editor?.isFocused && references?.length) updateMenu(editor);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [references?.length]);
  if (!editor) return null;

  const btn = (name: string, title: string, active: boolean, run: () => void, text: React.ReactNode) => (
    <button key={name} type="button" title={title} aria-label={title} aria-pressed={active} onMouseDown={(e) => e.preventDefault()} onClick={run}>
      {text}
    </button>
  );
  const inTable = editor.isActive("table");

  return (
    <div className="rich-editor" style={{ position: "relative" }} ref={wrapRef}>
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
      {menu && (
        <div className="ref-menu" role="listbox" aria-label="Odwołanie do artefaktu" style={menu.place ? { ...menu.place, right: "auto" } : undefined}>
          {refMatches(references ?? [], menu.query).map((r, i) => (
            <button
              key={r.id}
              type="button"
              role="option"
              aria-selected={i === menu.index}
              className={i === menu.index ? "on" : ""}
              onMouseDown={(e) => {
                e.preventDefault();
                pickRef(r);
              }}
            >
              <b>{r.key}</b> {r.title}
            </button>
          ))}
          {refMatches(references ?? [], menu.query).length === 0 && <span className="muted small">Brak artefaktu „{menu.query}”.</span>}
        </div>
      )}
      {error && <p className="error" style={{ margin: "4px 10px" }}>{error}</p>}
    </div>
  );
}
