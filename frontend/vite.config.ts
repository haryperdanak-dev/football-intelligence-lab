import { defineConfig, type Plugin } from 'vite';
import react from '@vitejs/plugin-react';

// Repair placeholder URLs in the existing scaffold during compilation.
// This preserves the current dashboard while the data client is refactored.
function repairScaffoldUrls(): Plugin {
  return {
    name: 'repair-scaffold-urls',
    enforce: 'pre',
    transform(source, id) {
      if (!id.endsWith('/src/App.tsx')) return null;
      return source
        .replaceAll('https://<scrubbed-url-domain>/statsbomb/open-data/master/data', 'https://<scrubbed-url-domain>/statsbomb/open-data/master/data')
        .replaceAll('https://<scrubbed-url-domain>/haryperdanak-dev/football-intelligence-lab', 'https://<scrubbed-url-domain>/haryperdanak-dev/football-intelligence-lab')
        .replaceAll('https://<scrubbed-url-domain>/statsbomb/open-data', 'https://<scrubbed-url-domain>/statsbomb/open-data');
    },
  };
}

export default defineConfig({ plugins: [repairScaffoldUrls(), react()], base: '/' });
