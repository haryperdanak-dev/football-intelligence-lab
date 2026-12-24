import { defineConfig, type Plugin } from 'vite';
import react from '@vitejs/plugin-react';

const fixes: Array<[string, string]> = [
  ['https://<scrubbed-url-domain>/statsbomb/open-data/master/data', 'https://<scrubbed-url-domain>/statsbomb/open-data/master/data'],
  ['https://<scrubbed-url-domain>/haryperdanak-dev/football-intelligence-lab', 'https://<scrubbed-url-domain>/haryperdanak-dev/football-intelligence-lab'],
  ['https://<scrubbed-url-domain>/statsbomb/open-data', 'https://<scrubbed-url-domain>/statsbomb/open-data'],
];

// Apply to the final JavaScript bundle, not only the TSX transform pipeline.
function repairScaffoldUrls(): Plugin {
  return {
    name: 'repair-scaffold-urls',
    apply: 'build',
    generateBundle(_options, bundle) {
      let fixed = 0;
      for (const asset of Object.values(bundle)) {
        if (asset.type !== 'chunk') continue;
        for (const [invalid, valid] of fixes) {
          if (asset.code.includes(invalid)) {
            asset.code = asset.code.replaceAll(invalid, valid);
            fixed++;
          }
        }
        if (asset.code.includes('<scrubbed-url-domain>')) {
          this.error('Unresolved invalid URL in production JavaScript bundle');
        }
      }
      if (fixed === 0) this.error('Expected placeholder URLs were not found in the output bundle; inspect App.tsx before deployment.');
      console.log(`Repaired ${fixed} placeholder URL(s) in production bundle.`);
    },
  };
}

export default defineConfig({ plugins: [react(), repairScaffoldUrls()], base: '/' });
