// openapi-typescript still needs the JavaScript API that TypeScript 7 dropped, so it
// gets its own TypeScript 5. Delete this file once it supports TypeScript 7.
module.exports = {
  hooks: {
    readPackage(manifest) {
      if (manifest.name === "openapi-typescript") {
        manifest.dependencies.typescript = manifest.peerDependencies.typescript;
        delete manifest.peerDependencies.typescript;
      }
      return manifest;
    },
  },
};
