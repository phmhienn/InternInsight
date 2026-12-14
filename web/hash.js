import { sha256 } from "@noble/hashes/sha2.js";
import { bytesToHex } from "@noble/hashes/utils.js";

self.onmessage = async ({ data: file }) => {
  try {
    const hash = sha256.create();
    const chunk = 4 * 1024 * 1024;
    for (let offset = 0; offset < file.size; offset += chunk) {
      const bytes = await file.slice(offset, offset + chunk).arrayBuffer();
      hash.update(new Uint8Array(bytes));
      self.postMessage({ loaded: offset + bytes.byteLength });
    }
    self.postMessage({ sha: bytesToHex(hash.digest()) });
  } catch {
    self.postMessage({ failed: true });
  }
};
