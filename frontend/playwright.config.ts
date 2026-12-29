import {defineConfig} from "@playwright/test";
export default defineConfig({testDir:"./e2e", workers:1, use:{baseURL:process.env.E2E_URL||"http://localhost:5173",headless:true,
 launchOptions:{executablePath:process.env.CHROMIUM_PATH||undefined,args:["--no-sandbox"]}},reporter:"list"});
