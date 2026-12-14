import { TreeView, type TreeNode } from '@mozabes/ygg-ui';
import { fileName, type Project } from './manifest';

/** Projects, their folders and STLs. Node ids are paths, so the route selects the node. */
function tree(project: Project): TreeNode {
  const root: TreeNode = { id: project.id, label: project.title, children: [] };
  for (const { path } of project.models) {
    const folders = path.split('/').slice(1, -1);
    let node = root;
    folders.forEach((folder, i) => {
      const id = [project.id, ...folders.slice(0, i + 1)].join('/');
      let child = node.children!.find((c) => c.id === id);
      if (!child) node.children!.push((child = { id, label: folder, children: [] }));
      node = child;
    });
    node.children!.push({ id: path, label: fileName(path) });
  }
  return root;
}

const ancestors = (path: string) => path.split('/').map((_, i, all) => all.slice(0, i + 1).join('/'));

export function Explorer({ projects, path, expanded, onExpandedChange, onSelect }: {
  projects: Project[];
  path: string;
  expanded: string[];
  onExpandedChange: (ids: string[]) => void;
  onSelect: (path: string) => void;
}) {
  return (
    <TreeView
      label="Projects and models"
      nodes={projects.map(tree)}
      selected={path || null}
      expanded={[...new Set([...expanded, ...ancestors(path).slice(0, -1)])]}
      onExpandedChange={onExpandedChange}
      onSelect={(id) => {
        const isProject = projects.some((p) => p.id === id);
        if (isProject || id.toLowerCase().endsWith('.stl')) onSelect(id);
      }}
    />
  );
}
