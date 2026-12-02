/**
 * Which documents a question searches, given the ticks in the document tree.
 * Free of React and Next.js imports so `node --test` runs it directly.
 */

/** localStorage key holding the IDs of the documents the student unticked. */
export const DESELECTED_KEY = 'mba-copilot:deselected-documents';

/**
 * The chat request's `document_ids`: `undefined` searches every document and `[]` none.
 * `null` means the document list hasn't loaded, so the ticks can't be honoured and
 * nothing may be asked yet. Only documents that exist now count, so a stale ID (say,
 * from a same-name re-upload) can't make a partial selection look complete.
 */
export function retrievalScope(
  selectedIds: readonly string[],
  documentIds: readonly string[],
  loaded: boolean,
): string[] | undefined | null {
  if (!loaded) return null;
  const selected = documentIds.filter((id) => selectedIds.includes(id));
  return selected.length === documentIds.length ? undefined : selected;
}

/** The status line's description of what a question will search. */
export function scopeLabel(
  selectedIds: readonly string[],
  documentIds: readonly string[],
  loaded: boolean,
): string {
  const scope = retrievalScope(selectedIds, documentIds, loaded);
  if (scope === null) return 'your documents';
  if (scope === undefined) return 'all documents';
  if (scope.length === 0) return 'no documents';
  return `${scope.length} selected document${scope.length === 1 ? '' : 's'}`;
}

/** After the documents load: tick every one except those the student unticked before. */
export function restoreSelection(
  documentIds: readonly string[],
  deselectedIds: readonly string[],
): string[] {
  return documentIds.filter((id) => !deselectedIds.includes(id));
}

/** The current documents that aren't ticked: what to remember across reloads. */
export function deselectedOf(
  documentIds: readonly string[],
  selectedIds: readonly string[],
): string[] {
  return documentIds.filter((id) => !selectedIds.includes(id));
}

/** A course: a top-level folder and the IDs of every document inside it (subfolders too). */
export interface Course {
  name: string;
  ids: string[];
}

/**
 * The courses in the document list, one per top-level folder, sorted by name.
 * Documents that sit at the top level, outside any folder, belong to no course.
 */
export function coursesOf(documents: readonly { id: string; filename: string }[]): Course[] {
  const byName = new Map<string, string[]>();
  for (const doc of documents) {
    const slash = doc.filename.indexOf('/');
    if (slash <= 0) continue;
    const name = doc.filename.slice(0, slash);
    byName.set(name, [...(byName.get(name) ?? []), doc.id]);
  }
  return [...byName.entries()]
    .map(([name, ids]) => ({ name, ids }))
    .sort((a, b) => a.name.localeCompare(b.name));
}

/**
 * Which picker button is lit: 'all' when every document is ticked, the course's name when
 * exactly that course's documents are ticked, or null for any other mix of ticks.
 */
export function activeCourse(
  selectedIds: readonly string[],
  documentIds: readonly string[],
  courses: readonly Course[],
): string | null {
  const selected = documentIds.filter((id) => selectedIds.includes(id));
  if (documentIds.length > 0 && selected.length === documentIds.length) return 'all';
  const match = courses.find(
    (c) => c.ids.length === selected.length && c.ids.every((id) => selected.includes(id)),
  );
  return match ? match.name : null;
}
