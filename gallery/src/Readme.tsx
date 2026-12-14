import { Code, Heading, Image, Link, List, SimpleTable, Stack, Text } from '@mozabes/ygg-ui';
import { isValidElement, type ReactElement, type ReactNode } from 'react';
import Markdown, { type Components } from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { fileUrl } from './manifest';

const external = (url: string) => /^[a-z]+:|^#/i.test(url);

/** A project's README.md, drawn with ygg-ui. */
export function Readme({ source, folder, baseUrl, repo, projectIds, hrefFor }: {
  source: string;
  folder: string;
  baseUrl: string;
  repo: string;
  projectIds: string[];
  hrefFor: (path: string) => string;
}) {
  const link = (url: string) => {
    if (external(url)) return url;
    const target = url.replace(/^\.\//, '').replace(/\/$/, '');
    if (projectIds.includes(target)) return hrefFor(target);
    return `${repo}/blob/main/${folder}/${target}`;
  };

  const components: Components = {
    h1: () => null, // the page header already shows it
    h2: ({ children }) => <Heading level={2} size="large">{children}</Heading>,
    h3: ({ children }) => <Heading level={3} size="medium">{children}</Heading>,
    p: ({ children }) => <Text as="div">{children}</Text>,
    a: ({ href = '', children }) => <Link href={link(href)}>{children}</Link>,
    img: ({ src, alt = '' }) =>
      typeof src === 'string' ? <Image rounded fit="contain" src={external(src) ? src : fileUrl(baseUrl, `${folder}/${src}`)} alt={alt} /> : null,
    ul: ({ children }) => <List items={items(children)} />,
    ol: ({ children }) => <List ordered items={items(children)} />,
    code: ({ children, className }) => (className ? <>{children}</> : <Code>{children}</Code>),
    pre: ({ children }) => {
      const code = children as ReactElement<{ className?: string; children?: ReactNode }>;
      return (
        <Code block copyable language={code.props.className?.replace('language-', '')}>
          {String(code.props.children).replace(/\n$/, '')}
        </Code>
      );
    },
    table: ({ children }) => <SimpleTable>{children}</SimpleTable>,
  };

  return (
    <Stack gap="large">
      <Markdown remarkPlugins={[remarkGfm]} components={components}>{source}</Markdown>
    </Stack>
  );
}

const items = (children: ReactNode) =>
  (Array.isArray(children) ? children : [children])
    .filter((c): c is ReactElement<{ children?: ReactNode }> => isValidElement(c))
    .map((c) => c.props.children);
