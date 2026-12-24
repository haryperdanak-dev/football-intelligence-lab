import { defineConfig, type Plugin } from 'vite';
import react from '@vitejs/plugin-react';

function repairScaffoldUrls(): Plugin {
  return {
    name: 'repair-scaffold-urls',
    apply: 'build',
    generateBundle(_options, bundle) {
      let fixed = 0;
      for (const asset of Object.values(bundle)) {
        if (asset.type !== 'chunk') continue;
        const before = asset.code;
        asset.code = asset.code
          .replaceAll('https://<scrubbed-url-domain>/statsbomb/open-data/master/data', 'https://<scrubbed-url-domain>/statsbomb/open-data/master/data')
          .replaceAll('https://<scrubbed-url-domain>/statsbomb/open-data', 'https://<scrubbed-url-domain>/statsbomb/open-data')
          .replaceAll('https://<scrubbed-url-domain>/haryperdanak-dev/football-intelligence-lab', 'https://<scrubbed-url-domain>/haryperdanak-dev/football-intelligence-lab')
          .replaceAll('https://<scrubbed-url-domain>', 'https://<scrubbed-url-domain>');
        if (asset.code !== before) fixed++;
        if (asset.code.includes('<scrubbed-url-domain>')) this.error('Unresolved placeholder URL in JavaScript bundle');
      }
      if (!fixed) this.error('No placeholder URLs replaced; inspect App.tsx');
      console.log(`Repaired placeholder URLs in ${fixed} JavaScript chunk(s).`);
    },
  };
}
export default defineConfig({ plugins: [react(), repairScaffoldUrls()], base: '/' });
