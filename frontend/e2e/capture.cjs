// Actual UI screenshots on the disposable local demo installation.
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");
(async () => {
  const out = process.env.CAPTURE_SCREENSHOTS;
  if (!out) throw Error("Set CAPTURE_SCREENSHOTS to an output folder");
  fs.mkdirSync(out, {recursive:true});
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM_PATH||undefined, headless:true,args:["--no-sandbox","--disable-dev-shm-usage","--single-process"]});
  const page = await browser.newPage({viewport:{width:1080,height:840},deviceScaleFactor:1.5});
  const base=process.env.E2E_URL;
  const password=process.env.DEMO_PASSWORD;
  async function login(email) {
    await page.goto(base+"/login");
    await page.getByLabel("Email").fill(email);
    await page.getByLabel("Пароль").fill(password);
    await page.getByRole("button",{name:"Войти",exact:true}).last().click();
    await page.getByRole("heading",{name:"Научные публикации"}).waitFor();
  }
  async function shot(name) {await page.screenshot({path:path.join(out,name+".png"),animations:"disabled"});}
  await login("reader@example.com");
  await page.getByText("[ДЕМО] Анализ текстовых данных",{exact:true}).waitFor();
  await shot("catalog");
  await page.getByText("[ДЕМО] Анализ текстовых данных",{exact:true}).locator("..").getByRole("link",{name:"Открыть публикацию"}).click();
  await page.getByText("Добавить отзыв",{exact:true}).waitFor();
  await page.screenshot({path:path.join(out,"publication.png"),fullPage:true,animations:"disabled"});
  await page.getByLabel("Текст отзыва").fill("Метод не полезный. Результаты слабые.");
  await page.getByLabel("Теги через запятую").fill("метод, данные");
  await page.getByRole("button",{name:"Отправить на модерацию"}).click();
  await page.getByText("Отзыв отправлен.",{exact:false}).waitFor();
  await page.getByRole("button",{name:"Выйти"}).click();
  await login("moderator@example.com");
  await page.getByRole("link",{name:"Модерация"}).click();
  await page.getByText("Метод не полезный. Результаты слабые.",{exact:true}).waitFor();
  await shot("moderation");
  await page.getByText("Метод не полезный. Результаты слабые.",{exact:true}).locator("..").getByRole("button",{name:"Одобрить"}).click();
  await page.getByRole("link",{name:"Аналитика"}).click();
  await page.getByText("Распределение тональности").waitFor();
  await page.waitForTimeout(700);
  await shot("dashboard");
  await browser.close();
})().catch(err=>{console.error(err);process.exit(1)});
