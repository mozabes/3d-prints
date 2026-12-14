import { Grid as Floor, OrbitControls } from '@react-three/drei';
import { Canvas } from '@react-three/fiber';
import { Button, Card, DescriptionList, ErrorState, Spinner, Stack, Text } from '@mozabes/ygg-ui';
import { useEffect, useState } from 'react';
import { Vector3, type BufferGeometry } from 'three';
import { STLLoader } from 'three/addons/loaders/STLLoader.js';
import { fileName, fileSize, type Model } from './manifest';
import styles from './gallery.module.css';

// Filament colours are data, not theme colours.
const FILAMENTS = [
  { name: 'Green', hex: '#4cc417' },
  { name: 'Orange', hex: '#f2762e' },
  { name: 'Blue', hex: '#3b7ddd' },
  { name: 'White', hex: '#e8e6df' },
  { name: 'Black', hex: '#2b2d31' },
];

const FOV = 35;

function useStl(url: string) {
  const [state, setState] = useState<{ geometry?: BufferGeometry; size?: Vector3; error?: boolean }>({});
  useEffect(() => {
    let live = true;
    let loaded: BufferGeometry | undefined;
    setState({});
    new STLLoader().loadAsync(url).then(
      (geometry) => {
        if (!live) return geometry.dispose();
        loaded = geometry;
        geometry.computeBoundingBox();
        const box = geometry.boundingBox!;
        const size = box.getSize(new Vector3());
        const centre = box.getCenter(new Vector3());
        geometry.translate(-centre.x, -centre.y, -box.min.z); // sit on the bed
        setState({ geometry, size });
      },
      () => live && setState({ error: true }),
    );
    return () => {
      live = false;
      loaded?.dispose();
    };
  }, [url]);
  return state;
}

export default function ModelView({ model, url }: { model: Model; url: string }) {
  const { geometry, size, error } = useStl(url);
  const [filament, setFilament] = useState(FILAMENTS[0]);
  const [view, setView] = useState(0);

  if (error) return <ErrorState title="Couldn't load this model" description={fileName(model.path)} />;

  // Frame the model's bounding sphere, so it fits from any angle.
  const radius = size ? size.length() / 2 : 1;
  const middle = size ? size.z / 2 : 0;
  const distance = (radius / Math.sin((FOV / 2) * (Math.PI / 180))) * 1.05;
  const from = new Vector3(2, -3, 2.2).setLength(distance);
  return (
    <Stack gap="large">
      <Card image={
        <div className={styles.stage}>
          {geometry && size ? (
            <Canvas
              key={`${url}-${view}`}
              frameloop="demand"
              camera={{ fov: FOV, up: [0, 0, 1], position: [from.x, from.y, from.z + middle], near: radius / 50, far: radius * 50 }}
              aria-label={`3D view of ${fileName(model.path)}. Drag to rotate, scroll to zoom.`}
            >
              <hemisphereLight args={['#ffffff', '#444444', 1.6]} position={[0, 0, 1]} />
              <directionalLight position={[1, -2, 3]} intensity={1.6} />
              <mesh geometry={geometry}>
                <meshStandardMaterial color={filament.hex} roughness={0.6} />
              </mesh>
              <Floor rotation={[Math.PI / 2, 0, 0]} position={[0, 0, -0.05]} infiniteGrid cellSize={10} sectionSize={50} cellColor="#8a8f98" sectionColor="#8a8f98" fadeDistance={radius * 10} />
              <OrbitControls makeDefault target={[0, 0, middle]} />
            </Canvas>
          ) : (
            <Spinner label="Loading model" />
          )}
        </div>
      } />

      <Stack direction="row" gap="medium" wrap>
        {FILAMENTS.map((f) => (
          <Button key={f.name} aria-pressed={f === filament} variant={f === filament ? 'primary' : 'default'} onClick={() => setFilament(f)}>
            {f.name}
          </Button>
        ))}
        <Button variant="text" onClick={() => setView(view + 1)}>Reset view</Button>
        <Button href={url} download={fileName(model.path)}>Download STL</Button>
      </Stack>

      <DescriptionList
        items={[
          { term: 'Size', description: size ? `${size.x.toFixed(1)} × ${size.y.toFixed(1)} × ${size.z.toFixed(1)} mm` : '…' },
          { term: 'Triangles', description: geometry ? (geometry.attributes.position.count / 3).toLocaleString() : '…' },
          { term: 'File', description: <Text as="span" mono>{`${model.path} (${fileSize(model.size)})`}</Text> },
        ]}
      />
    </Stack>
  );
}
