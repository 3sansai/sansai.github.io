const { execFileSync } = require('child_process');

// Run before Hexo scans source, including direct hexo generate calls.
hexo.extend.filter.register('after_init', function () {
  if (!['g', 'generate', 's', 'server', 'd', 'deploy'].includes(hexo.env.cmd)) return;
  // A bare hexo deploy otherwise reuses stale files in public/.
  if (['d', 'deploy'].includes(hexo.env.cmd)) hexo.env.args.generate = true;
  execFileSync('python3', ['-B', 'tools/sync-fat-loss.py'], {
    cwd: hexo.base_dir, stdio: 'inherit'
  });
});
