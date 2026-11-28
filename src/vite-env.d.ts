/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** 'offline' (default). Future: 'antics'. */
  readonly VITE_NET_MODE?: string;
}
interface ImportMeta {
  readonly env: ImportMetaEnv;
}
