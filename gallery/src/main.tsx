import '@mozabes/ygg-ui/styles';
import { Container, Link, Navbar, Stack, ThemeToggle } from '@mozabes/ygg-ui';
import { StrictMode, useEffect, useSyncExternalStore } from 'react';
import { createRoot } from 'react-dom/client';
import { PrintGallery } from './PrintGallery';

const subscribe = (onChange: () => void) => {
  window.addEventListener('hashchange', onChange);
  return () => window.removeEventListener('hashchange', onChange);
};
const readPath = () => decodeURIComponent(window.location.hash.replace(/^#\/?/, ''));
const hrefFor = (path: string) => `#/${path.split('/').map(encodeURIComponent).join('/')}`;

function App() {
  const path = useSyncExternalStore(subscribe, readPath);
  useEffect(() => {
    window.scrollTo(0, 0); // returns a Promise in new Chrome, which React would take for a cleanup
  }, [path]);
  return (
    <>
      <Navbar
        contained="xLarge"
        brand={<Link href={hrefFor('')}>3D prints</Link>}
        actions={<ThemeToggle auto target="html" />}
      />
      <Container size="xLarge" as="main">
        <Stack padding="large" gap="large">
          <PrintGallery baseUrl="./prints/" path={path} hrefFor={hrefFor} onNavigate={(p) => (window.location.hash = hrefFor(p))} />
        </Stack>
      </Container>
    </>
  );
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
