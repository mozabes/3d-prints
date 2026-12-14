import { Button, Card, Drawer, EmptyState, ErrorState, Grid, Heading, Image, Lightbox, PageHeader, Row, RowList, Spinner, Stack, Text, useMediaQuery } from '@mozabes/ygg-ui';
import { lazy, Suspense, useEffect, useState } from 'react';
import { Explorer } from './Explorer';
import { fileName, fileSize, fileUrl, type Manifest, type Project } from './manifest';
import { Readme } from './Readme';
import styles from './gallery.module.css';

const ModelView = lazy(() => import('./ModelView'));

export interface PrintGalleryProps {
  /** Folder holding manifest.json and the files, ending in `/`. */
  baseUrl: string;
  /** '' for the overview, `gridfinity` for a project, or a model's path. */
  path: string;
  /** The URL of a path, for links. */
  hrefFor: (path: string) => string;
  /** Go to a path (used by the file tree). */
  onNavigate: (path: string) => void;
}

export function PrintGallery({ baseUrl, path, hrefFor, onNavigate }: PrintGalleryProps) {
  const [manifest, setManifest] = useState<Manifest>();
  const [failed, setFailed] = useState(false);
  const [expanded, setExpanded] = useState<string[]>([]);
  const [browsing, setBrowsing] = useState(false);
  const narrow = useMediaQuery('(max-width: 52rem)');

  useEffect(() => {
    fetch(`${baseUrl}manifest.json`)
      .then((r) => (r.ok ? r.json() : Promise.reject(r.status)))
      .then(setManifest, () => setFailed(true));
  }, [baseUrl]);
  useEffect(() => {
    setBrowsing(false);
  }, [path]);

  if (failed) return <ErrorState title="Couldn't load the prints" />;
  if (!manifest) return <Spinner label="Loading prints" />;

  const project = manifest.projects.find((p) => p.id === path.split('/')[0]);
  const model = project?.models.find((m) => m.path === path);
  const explorer = (
    <Explorer projects={manifest.projects} path={path} expanded={expanded} onExpandedChange={setExpanded} onSelect={onNavigate} />
  );

  const content = !path ? (
    <Overview manifest={manifest} baseUrl={baseUrl} hrefFor={hrefFor} />
  ) : model && project ? (
    <Stack gap="large">
      <PageHeader back={{ label: project.title, href: hrefFor(project.id) }} title={fileName(model.path)} />
      <Suspense fallback={<Spinner label="Loading viewer" />}>
        <ModelView key={model.path} model={model} url={fileUrl(baseUrl, model.path)} />
      </Suspense>
    </Stack>
  ) : project && path === project.id ? (
    <ProjectPage key={project.id} project={project} manifest={manifest} baseUrl={baseUrl} hrefFor={hrefFor} />
  ) : (
    <Stack gap="large" align="center">
      <EmptyState title="Nothing here" description="That project or model doesn't exist." />
      <Button href={hrefFor('')}>All projects</Button>
    </Stack>
  );

  if (narrow) {
    return (
      <Stack gap="large">
        <Stack direction="row">
          <Button onClick={() => setBrowsing(true)}>Browse files</Button>
        </Stack>
        {content}
        <Drawer open={browsing} onClose={() => setBrowsing(false)} label="Files" placement="start">{explorer}</Drawer>
      </Stack>
    );
  }
  return (
    <Grid aside="start" asideWidth="17rem" gap="2xLarge" stickyAside>
      <div>{explorer}</div>
      <div className={styles.main}>{content}</div>
    </Grid>
  );
}

function Overview({ manifest, baseUrl, hrefFor }: { manifest: Manifest; baseUrl: string; hrefFor: (p: string) => string }) {
  return (
    <Stack gap="2xLarge">
      <PageHeader title="3D prints" subtitle="Things I print on an Elegoo Centauri Carbon. Open a project, or any model in 3D." />
      <Grid minColumnWidth="18rem" gap="large">
        {manifest.projects.map((p) => (
          <Card
            key={p.id}
            href={hrefFor(p.id)}
            interactive
            image={p.cover ? <Image src={fileUrl(baseUrl, p.cover)} alt="" ratio={4 / 3} fit="contain" /> : undefined}
          >
            <Stack gap="small">
              <Heading level={2} size="large">{p.title}</Heading>
              <Text tone="muted" lines={3}>{p.summary}</Text>
              <Text size="small" tone="faint">{p.models.length} models</Text>
            </Stack>
          </Card>
        ))}
      </Grid>
    </Stack>
  );
}

function ProjectPage({ project, manifest, baseUrl, hrefFor }: { project: Project; manifest: Manifest; baseUrl: string; hrefFor: (p: string) => string }) {
  const [shown, setShown] = useState<number | null>(null);
  const label = (image: string) => image.slice(project.id.length + 1);
  // Images the README already shows aren't repeated below it.
  const images = project.images.filter((image) => !project.readme.includes(`](${label(image)})`));
  return (
    <Stack gap="2xLarge">
      <PageHeader
        back={{ label: 'All projects', href: hrefFor('') }}
        title={project.title}
        subtitle={`${project.models.length} models`}
        actions={<Button href={`${manifest.repo}/tree/main/${project.id}`} target="_blank">View on GitHub</Button>}
      />

      <Readme
        source={project.readme}
        folder={project.id}
        baseUrl={baseUrl}
        repo={manifest.repo}
        projectIds={manifest.projects.map((p) => p.id)}
        hrefFor={hrefFor}
      />

      {images.length > 0 && (
        <Stack gap="large">
          <Heading level={2} size="large">Images</Heading>
          <Grid minColumnWidth="11rem" gap="medium">
            {images.map((image, i) => (
              <Card
                key={image}
                interactive
                onClick={() => setShown(i)}
                aria-label={`Enlarge ${label(image)}`}
                image={<Image src={fileUrl(baseUrl, image)} alt={label(image)} ratio={1} fit="contain" />}
              />
            ))}
          </Grid>
          <Lightbox
            items={images.map((image) => ({ src: fileUrl(baseUrl, image), alt: label(image), caption: label(image) }))}
            index={shown}
            onIndexChange={setShown}
          />
        </Stack>
      )}

      <Stack gap="large">
        <Heading level={2} size="large">Models</Heading>
        <RowList>
          {project.models.map((m) => (
            <Row key={m.path} href={hrefFor(m.path)} end={<Text size="small" tone="muted">{fileSize(m.size)}</Text>}>
              <Text>{m.path.slice(project.id.length + 1)}</Text>
            </Row>
          ))}
        </RowList>
      </Stack>
    </Stack>
  );
}
