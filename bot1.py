const puppeteer = require('puppeteer-extra');
const StealthPlugin = require('puppeteer-extra-plugin-stealth');
const readline = require('readline');

puppeteer.use(StealthPlugin());

const delay = (min, max) => new Promise(res => setTimeout(res, Math.floor(Math.random() * (max - min + 1)) + min));

// Переменная для управления паузой
let isPaused = false;

// Настройка отслеживания клавиатуры в терминале VS Code
readline.emitKeypressEvents(process.stdin);
if (process.stdin.isTTY) {
  process.stdin.setRawMode(true);
}

process.stdin.on('keypress', (str, key) => {
  // Если нажата клавиша "P" или "p" — меняем режим паузы
  if (key.name === 'p') {
    isPaused = !isPaused;
    if (isPaused) {
      console.log('\n⏸️  ПАУЗА: Бот встанет на паузу после завершения текущего раунда ставки...');
    } else {
      console.log('\n▶️  ПРОДОЛЖЕНИЕ: Скрипт возобновляет работу!');
    }
  }
  // Сохраняем стандартный выход через Ctrl+C
  if (key.ctrl && key.name === 'c') {
    process.exit();
  }
});

(async () => {
  console.log('🔗 Пытаюсь подключиться к Chrome на порту 9222...');
  console.log('💡 Нажмите клавишу [ P ] в этом терминале, чтобы ПОСТАВИТЬ НА ПАУЗУ или ПРОДОЛЖИТЬ.');
  
  let browser;
  try {
    browser = await puppeteer.connect({
      browserURL: 'http://127.0.0.1:9222',
      defaultViewport: null
    });
  } catch (err) {
    console.error('❌ Ошибка подключения. Убедитесь, что Chrome открыт с нужным портом!');
    return;
  }

  const pages = await browser.pages();
  let page = pages.find(p => p.url().includes('://free-litecoin.com'));

  if (!page) {
    console.log('❌ Ошибка: Вкладка ://free-litecoin.com не найдена.');
    return;
  }

  console.log('🎯 Успешно подключились к вкладке игры!');
  
  const inputSelector = '#betmoney';
  const resultSelector = '#winlose';

  async function setBaseBet() {
    console.log('⌨️ Выставляем базовую ставку: 0.00000002');
    await page.focus(inputSelector);
    await page.click(inputSelector);
    
    await page.keyboard.down('Control');
    await page.keyboard.press('KeyA');
    await page.keyboard.up('Control');
    await page.keyboard.press('Backspace');
    
    const baseBetText = '0.00000004';
    for (const char of baseBetText) {
      await page.keyboard.type(char);
      await delay(40, 100);
    }
    await delay(300, 600);
  }

  // Основной цикл
  while (true) {
    try {
      // ПРОВЕРКА НА ПАУЗУ перед началом нового круга ставок
      while (isPaused) {
        await delay(500, 500); // Бот просто «спит» и проверяет флаг каждые полсекунды
      }

      await setBaseBet();
      let circleFinished = false;

      while (!circleFinished) {
        // Дополнительная проверка на паузу внутри круга удвоений (на всякий случай)
        while (isPaused) {
          await delay(500, 500);
        }

        await page.focus(inputSelector);

        console.log('🤖 Делаем ставку LOW (Клавиша L)...');
        await page.keyboard.press('KeyL');

        await delay(900, 1400);

        const resultText = await page.evaluate((sel) => {
          const el = document.querySelector(sel);
          return el ? el.innerText.trim() : '';
        }, resultSelector);

        console.log(`Результат на странице: "${resultText}"`);

        if (resultText.toLowerCase().includes('won')) {
          console.log('🎉 ВЫИГРЫШ! Сбрасываем круг к базовой ставке.');
          circleFinished = true;
          await delay(800, 1500); 
        } 
        else if (resultText.toLowerCase().includes('lost')) {
          console.log('❌ ПРОИГРЫШ! Удваиваем ставку (Клавиша C)...');
          await page.keyboard.press('KeyC');
          await delay(600, 1200);
        } 
        else {
          console.log('Результат не определен. Пробуем еще раз...');
          await delay(1000, 1500);
        }
      }
    } catch (e) {
      console.log('Внутренний сбой сессии, перезапуск цикла...', e.message);
      await delay(2000, 2000);
    }
  }
})();
