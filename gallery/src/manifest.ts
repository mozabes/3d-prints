export interface Model { path: string; size: number }
export interface Project {
  id: string;
  title: string;
  summary: string;
  readme: string;
  cover?: string;
  images: string[];
  models: Model[];
}
export interface Manifest { repo: string; projects: Project[] }

/** A file path as a URL under the folder the manifest was served from. */
export const fileUrl = (baseUrl: string, path: string) => baseUrl + path.split('/').map(encodeURIComponent).join('/');

export const fileName = (path: string) => path.slice(path.lastIndexOf('/') + 1);

export const fileSize = (bytes: number) =>
  bytes < 1_000_000 ? `${Math.round(bytes / 1000)} KB` : `${(bytes / 1_000_000).toFixed(1)} MB`;
