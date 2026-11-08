// Verification must not load environment or credential files.
import config from "./vite.config";
export default { ...config, envDir: false };
