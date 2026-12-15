/**
 * LiveSports808 Multi-Sport M3U8 Stream Scraper (Super Complete Edition)
 * Uses LiveSports808 JSON APIs + Chrome DevTools Protocol / Puppeteer
 * with request filtering & parallel tab workers to extract live HLS (.m3u8) streams
 * complete with HTTP-Referer & HTTP-User-Agent headers (Zero 403).
 *
 * Supported Categories:
 * 1. Timnas Indonesia (Priority #1)
 * 2. Sepak Bola (Football)
 * 3. Badminton / Bulu Tangkis (BWF, Masters, Open)
 * 4. Bola Basket (NBA, EuroLeague, NCAA, IBL)
 * 5. Bola Voli (Korean V-League, Proliga, VNL)
 * 6. Motorsport, Tenis, UFC/Tinju & Olahraga Lainnya
 */

const fs = require('fs');
const path = require('path');
const puppeteer = require('puppeteer');

const PORTAL_URLS = [
    'https://www.livesports808.li/',
    'https://livesports808.li/'
];
const SCHEDULES_API = 'https://dapiab.aifvfjuf56juh.cfd/api/merge/schedules?d=idn.livesports808.li&lang=4';
const CHANNELS_API = 'https://cfapi.aifvfjuf56juh.cfd/gated81744a55617520af659bb1060/api/merge/getMatchChannels?d=idn.livesports808.li';
const DEFAULT_PLAYER_HOST = 'https://ppdd20.playaindg12.xyz';
const DEFAULT_REFERER_SITE = 'https://www.tigoals245.com/';
const DEFAULT_USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36';
const DEFAULT_LOGO = 'https://lookaside.fbsbx.com/lookaside/crawler/media/?media_id=100067608762978';
const DEFAULT_STANDBY_STREAM = 'https://live3979.zundrixmediapipeline.com/live/channel1.m3u8';

const OUTPUT_FILE = path.join(__dirname, 'livesports.m3u');
const DATA_JSON_FILE = path.join(__dirname, 'livesports_data.json');
const MAX_CONCURRENT_TABS = 4;
const CACHE_MAX_AGE_MS = 90 * 60 * 1000; // 90 minutes

const TRANSLATION_MAP = {
    "men's/women's": 'Putra/Putri',
    'round of 32': 'Babak 32 Besar',
    'round of 16': 'Babak 16 Besar',
    'round of 8': 'Babak 8 Besar',
    'quarter-final': 'Perempat Final',
    'quarterfinal': 'Perempat Final',
    'quarter finals': 'Perempat Final',
    'quarter final': 'Perempat Final',
    'semi-final': 'Semifinal',
    'semifinal': 'Semifinal',
    'semi finals': 'Semifinal',
    'semi final': 'Semifinal',
    'final': 'Final',
    'day 1': 'Hari 1',
    'day 2': 'Hari 2',
    'day 3': 'Hari 3',
    'day 4': 'Hari 4',
    'day 5': 'Hari 5',
    'day 6': 'Hari 6',
    'day 7': 'Hari 7',
    'court 1': 'Lapangan 1',
    'court 2': 'Lapangan 2',
    'court 3': 'Lapangan 3',
    'court 4': 'Lapangan 4',
    'court 5': 'Lapangan 5',
    'chinese taipei': 'Taiwan',
    'philippines': 'Filipina',
    'singapore': 'Singapura',
    'thailand': 'Thailand',
    'malaysia': 'Malaysia',
    'indonesia': 'Indonesia',
    'japan': 'Jepang',
    'south korea': 'Korea Selatan',
    'north korea': 'Korea Utara',
    'korea': 'Korea',
    'china': 'China',
    'denmark': 'Denmark',
    'england': 'Inggris',
    'france': 'Prancis',
    'germany': 'Jerman',
    'spain': 'Spanyol',
    'italy': 'Italia',
    'netherlands': 'Belanda',
    'portugal': 'Portugal',
    'brazil': 'Brasil',
    'india': 'India',
    'international friendly': 'Laga Persahabatan',
    'friendly': 'Laga Persahabatan',
    'u-17 asian cup': 'Piala Asia U-17',
    'asian cup': 'Piala Asia',
    'world cup': 'Piala Dunia',
    'women': 'Putri'
};

const SORTED_TRANSLATION_ENTRIES = Object.entries(TRANSLATION_MAP).sort((a, b) => b[0].length - a[0].length);

function translateToIndonesian(text) {
    if (!text) return text;
    let res = text;
    for (const [k, v] of SORTED_TRANSLATION_ENTRIES) {
        const escaped = k.replace(/[-/\\^$*+?.()|[\]{}]/g, '\\$&');
        const reg = new RegExp('\\b' + escaped + '\\b', 'gi');
        res = res.replace(reg, v);
    }
    return res;
}

function formatWibTime(epochMs) {
    if (!epochMs || Number.isNaN(epochMs)) return '';
    try {
        const wib = new Date(epochMs + 7 * 3600 * 1000);
        const dd = String(wib.getUTCDate()).padStart(2, '0');
        const mm = String(wib.getUTCMonth() + 1).padStart(2, '0');
        const hh = String(wib.getUTCHours()).padStart(2, '0');
        const min = String(wib.getUTCMinutes()).padStart(2, '0');
        return `${dd}/${mm} ${hh}:${min} WIB`;
    } catch (e) {
        return '';
    }
}

function isTopFootballLeague(leagueName, titleText) {
    const lg = (leagueName || '').toLowerCase();
    const title = (titleText || '').toLowerCase();

    // Reject youth/reserve/women club matches & explicit lower divisions / non-top domestic leagues
    if (/(women|putri|\(w\)|nữ|futsal|esports|u21|u-21|u19|u-19|reserves|\bii\b)/.test(lg + ' ' + title)) {
        return false;
    }
    if (/(thailand|piala\s*fa\s*thai|bangladesh|myanmar|mesir|egypt|kolombia|colombia|league\s*one|league\s*two|championship|premier\s*league\s*cup|efl\s*trophy|la\s*liga\s*2|segunda|serie\s*b|serie\s*c|bundesliga\s*2|2\.\s*bundesliga|ligue\s*2|bahrain|libya|lebanon|jamaica|iraq|syria|kuwait|oman|israel|kenya|ghana|uganda|ethiopia|hong\s*kong|singapore|india|vietnam|austria)/.test(lg)) {
        return false;
    }

    // Check top competitions whitelist (supports Indonesian-localized names from lang=4 and English names)
    return /(inggris:\s*liga\s*primer|english\s*premier\s*league|\bpremier\s*league\b|\bepl\b|inggris:\s*piala\s*fa|\bfa\s*cup\b|carabao\s*cup|piala\s*efl|efl\s*cup|\bla\s*liga\b|spanyol:\s*la\s*liga|copa\s*del\s*rey|\bserie\s*a\b|italia:\s*serie\s*a|coppa\s*italia|\bbundesliga\b|dfb[\s-]*pokal|\bligue\s*1\b|coupe\s*de\s*france|\beredivisie\b|primeira\s*liga|liga\s*portugal|champions\s*league|liga\s*champions|europa\s*league|liga\s*eropa|conference\s*league|liga\s*konferensi|uefa\s*super\s*cup|piala\s*super\s*uefa|nations\s*league|liga\s*1\s*indonesia|bri\s*liga\s*1|indonesia:\s*liga\s*1|liga\s*2\s*indonesia|piala\s*presiden|piala\s*indonesia|piala\s*aff|asean\s*championship|asean\s*club\s*championship|shopee\s*cup|sea\s*games|major\s*league\s*soccer|\bmls\b|saudi\s*pro\s*league|liga\s*profesional\s*saudi|copa\s*libertadores|afc\s*champions|liga\s*champions\s*afc|asian\s*cup|piala\s*asia|afc\s*u23|world\s*cup|piala\s*dunia|uefa\s*euro|\beuro\s*20\d\d|copa\s*am[eé]rica|africa\s*cup|piala\s*afrika|afcon|gold\s*cup|intercontinental\s*cup|piala\s*dunia\s*antarklub|olimpiade|olympic)/.test(lg);
}

function isTopBasketballLeague(leagueName, titleText) {
    const lg = (leagueName || '').toLowerCase();
    const title = (titleText || '').toLowerCase();
    if (/(ncaa|g\s*league|wnba|2k|esports|u\d+|women|putri|3x3|cba\b|kbl\b|b\.?\s*league|pba\b)/.test(lg + ' ' + title)) {
        return false;
    }
    return /(\bnba\b|nba\s*cup|nba\s*playoffs|national\s*basketball\s*association|euroleague|euro\s*league|ibl\s*indonesia|indonesian\s*basketball\s*league|fiba\s*world\s*cup|fiba\s*asia|eurobasket|fiba\s*americup|piala\s*dunia\s*basket|piala\s*asia\s*basket|olympic|olimpiade)/.test(lg);
}

function classifySport(matchType, leagueName, titleText) {
    const combined = `${leagueName || ''} ${titleText || ''}`.toLowerCase();
    const titleLow = (titleText || '').toLowerCase();

    // Only allow Football (1), Basketball (2), and Badminton (under 99/others)
    if (matchType === 1) {
        const isTimnasId = /\bindonesia\b|\b(idn|ina)\b/.test(titleLow) && !/(indonesia:\s*liga|bri\s*liga)/.test(combined);
        if (isTimnasId) {
            return { sport: 'Timnas Indonesia', groupTitle: '⭐ TIMNAS INDONESIA', upcomingGroup: '⭐ TIMNAS INDONESIA', category: 'football' };
        }
        if (!isTopFootballLeague(leagueName, titleText)) {
            return null;
        }
        return { sport: 'Sepak Bola', groupTitle: '⚽ LIVE SEPAK BOLA', upcomingGroup: '📅 JADWAL SEPAK BOLA', category: 'football' };
    }

    if (matchType === 2) {
        const isTimnasBasketId = /\bindonesia\b|\b(idn|ina)\b/.test(titleLow) && !/(ibl|liga)/.test(combined);
        if (isTimnasBasketId) {
            return { sport: 'Timnas Basket Indonesia', groupTitle: '⭐ TIMNAS INDONESIA', upcomingGroup: '⭐ TIMNAS INDONESIA', category: 'basketball' };
        }
        if (!isTopBasketballLeague(leagueName, titleText)) {
            return null;
        }
        return { sport: 'Bola Basket', groupTitle: '🏀 LIVE BASKET', upcomingGroup: '📅 JADWAL BASKET', category: 'basketball' };
    }

    // matchType === 99 / others -> ONLY accept Badminton / Bulu Tangkis
    if (/(badminton|bwf|bulu\s*tangkis|thomas\s*cup|uber\s*cup|sudirman\s*cup|all\s*england|kumamoto\s*masters|indonesia\s*masters|indonesia\s*open|japan\s*open|korea\s*open|malaysia\s*open|denmark\s*open|french\s*open|singapore\s*open|thailand\s*open|swiss\s*open|china\s*open|world\s*tour\s*finals|court\s*\d)/.test(combined)) {
        if (/(volleyball|volley|v-league|vnl|proliga|tennis|atp|wta|padel|squash)/.test(combined)) {
            return null;
        }
        return { sport: 'Badminton', groupTitle: '🏸 LIVE BADMINTON', upcomingGroup: '📅 JADWAL BADMINTON', category: 'others' };
    }

    // Skip non-target sports (volleyball, tennis, motorsport, UFC, etc.)
    return null;
}

function getLiveStageLabel(matchType, state) {
    if (matchType === 1) {
        switch (state) {
            case 1: return 'Babak 1';
            case 2: return 'Turun Minum';
            case 3: return 'Babak 2';
            case 4: return 'Babak Tambahan';
            case 5: return 'Adu Penalti';
            default: return 'LIVE';
        }
    }
    if (matchType === 2) {
        switch (state) {
            case 1: return 'Kuarter 1';
            case 2: return 'Kuarter 2';
            case 3: return 'Kuarter 3';
            case 4: return 'Kuarter 4';
            case 50: return 'Turun Minum';
            default: return 'LIVE';
        }
    }
    return 'LIVE';
}

async function fetchJsonSafe(url) {
    try {
        const res = await fetch(url, {
            headers: {
                'User-Agent': DEFAULT_USER_AGENT,
                'Referer': PORTAL_URLS[0],
                'Accept': 'application/json'
            },
            signal: AbortSignal.timeout(12000)
        });
        if (!res.ok) return null;
        return await res.json();
    } catch (e) {
        console.log(`[WARN] API fetch gagal (${url}): ${e.message}`);
        return null;
    }
}

async function fetchMatchesFromApi() {
    console.log('[INFO] Mengambil jadwal & daftar channel aktif dari LiveSports808 API...');
    const [schedulesData, channelsData] = await Promise.all([
        fetchJsonSafe(`${SCHEDULES_API}&_t=${Date.now()}`),
        fetchJsonSafe(CHANNELS_API)
    ]);

    if (!schedulesData || !Array.isArray(schedulesData.matchList)) {
        return null;
    }

    const activeChannelMap = new Map();
    if (Array.isArray(channelsData)) {
        channelsData.forEach(c => {
            if (c && c.matchId) activeChannelMap.set(String(c.matchId), c);
        });
    }

    const liveMatches = [];
    const upcomingMatches = [];

    for (const m of schedulesData.matchList) {
        const matchId = String(m.matchId || '');
        if (!matchId) continue;

        const state = Number(m.state || 0);
        const matchType = Number(m.matchType || 1);
        const hasChannel = Boolean(m.hasChannel) || activeChannelMap.has(matchId);

        // Finished/postponed check: state < 0 means finished (-1) or postponed (-11..-14)
        if (state < 0) continue;

        const isLive = state > 0 || hasChannel;
        const rawLeague = translateToIndonesian(m.leagueEn || '');
        const home = translateToIndonesian(m.homeName || '');
        const away = translateToIndonesian(m.awayName || '');

        let rawTitle = away && away !== home ? `${home} vs ${away}` : home;
        if (!rawTitle) rawTitle = rawLeague || `Match ${matchId}`;

        const fullTitle = rawLeague ? `[${rawLeague}] ${rawTitle}` : rawTitle;
        const classified = classifySport(matchType, rawLeague, rawTitle);
        if (!classified) continue; // Ignore sports outside Football, Badminton, Basketball

        const { sport, groupTitle, upcomingGroup, category } = classified;
        const stageLabel = getLiveStageLabel(matchType, state);
        const score = (m.homeScore !== undefined && m.awayScore !== undefined)
            ? `${m.homeScore}-${m.awayScore}`
            : '';

        const logo = m.leagueLogo || m.homeLogoUrl || DEFAULT_LOGO;
        const safeLogo = logo.startsWith('http://') ? logo : (logo || DEFAULT_LOGO);
        const slug = m.teamLink ? `/${category}/${matchId}-${m.teamLink}.html` : `/${category}/${matchId}.html`;
        const kickoffMs = Number(m.matchTime_t || 0);
        const kickoffDisplay = formatWibTime(kickoffMs);

        // Skip upcoming matches beyond 48 hours or in the past (>2h ago)
        const nowMs = Date.now();
        if (!isLive && kickoffMs > 0 && (kickoffMs < nowMs - 2 * 3600 * 1000 || kickoffMs > nowMs + 48 * 3600 * 1000)) {
            continue;
        }

        const item = {
            matchId,
            href: `${DEFAULT_REFERER_SITE.replace(/\/$/, '')}${slug}`,
            tournament: rawLeague,
            homeTeam: home,
            awayTeam: away,
            matchTitle: rawTitle,
            fullTitle,
            sport,
            groupTitle,
            upcomingGroup,
            category,
            matchType,
            state,
            stageLabel,
            score,
            kickoffMs,
            kickoffDisplay,
            hasChannel,
            logo: safeLogo
        };

        if (isLive) {
            liveMatches.push(item);
        } else {
            upcomingMatches.push(item);
        }
    }

    upcomingMatches.sort((a, b) => (a.kickoffMs || 0) - (b.kickoffMs || 0));

    // Prioritize matches that already have confirmed active channels first
    liveMatches.sort((a, b) => Number(b.hasChannel) - Number(a.hasChannel));

    console.log(`[INFO] API menemukan ${liveMatches.length} laga LIVE (${activeChannelMap.size} dengan channel terkonfirmasi) & ${upcomingMatches.length} jadwal mendatang.`);
    return { liveMatches, upcomingMatches };
}

async function scrapeLiveMatchesFromDomFallback(browser) {
    const page = await browser.newPage();
    await page.setUserAgent(DEFAULT_USER_AGENT);
    await page.setViewport({ width: 1440, height: 900 });

    let loaded = false;
    for (const portal of PORTAL_URLS) {
        try {
            console.log(`[FALLBACK] Mencoba akses portal DOM: ${portal}...`);
            await page.goto(portal, { waitUntil: 'domcontentloaded', timeout: 25000 });
            await page.waitForSelector('a.match-item, a[href*="/others/"], a[href*="/football/"], a[href*="/basketball/"]', { timeout: 10000 }).catch(() => {});
            await new Promise(r => setTimeout(r, 2500));
            loaded = true;
            break;
        } catch (e) {
            console.log(`[WARN] Portal ${portal} gagal: ${e.message}`);
        }
    }

    if (!loaded) {
        await page.close().catch(() => {});
        return [];
    }

    const raw = await page.evaluate((defaultLogo) => {
        const results = [];
        const seen = new Set();
        const items = document.querySelectorAll('a.match-item, a[href*="/others/"], a[href*="/football/"], a[href*="/basketball/"]');

        items.forEach(el => {
            const href = el.getAttribute('href') || '';
            if (!href || seen.has(href)) return;

            const text = (el.innerText || '').trim();
            const isActiveBadge = Boolean(el.querySelector('.live.active, .ongoing'));
            const isLiveText = /\blive\b|\blangsung\b/i.test(text);
            if (!isActiveBadge && !isLiveText) return;

            seen.add(href);

            const leagueEl = el.querySelector('.league-name');
            const tournament = leagueEl ? leagueEl.innerText.trim() : '';
            const homeEl = el.querySelector('.home-team .team-name, .team-home, .home');
            const awayEl = el.querySelector('.away-team .team-name, .team-away, .away');
            let matchTitle = '';
            if (homeEl && awayEl) {
                matchTitle = `${homeEl.innerText.trim()} vs ${awayEl.innerText.trim()}`;
            } else {
                const lines = text.split('\n').map(l => l.trim()).filter(Boolean).filter(l => l !== tournament);
                matchTitle = lines.join(' - ') || tournament || 'Live Sports Match';
            }

            const idMatch = href.match(/\/(\d+)-/);
            const matchId = idMatch ? idMatch[1] : null;
            if (!matchId) return;

            let matchType = 1;
            if (href.includes('/basketball/')) matchType = 2;
            else if (href.includes('/others/')) matchType = 99;

            const imgEl = el.querySelector('img.league-logo, img.team-logo, img:not(.icon-live):not([alt="follow"])');
            const logo = imgEl ? (imgEl.src || defaultLogo) : defaultLogo;

            results.push({ matchId, href, tournament, matchTitle, matchType, logo });
        });

        return results;
    }, DEFAULT_LOGO);

    await page.close().catch(() => {});

    return raw.map(r => {
        const t = translateToIndonesian(r.tournament);
        const mt = translateToIndonesian(r.matchTitle);
        const fullTitle = t ? `[${t}] ${mt}` : mt;
        const classified = classifySport(r.matchType, t, mt);
        if (!classified) return null;
        return {
            ...r,
            tournament: t,
            matchTitle: mt,
            fullTitle,
            sport: classified.sport,
            groupTitle: classified.groupTitle,
            upcomingGroup: classified.upcomingGroup,
            category: classified.category,
            stageLabel: 'LIVE',
            score: ''
        };
    }).filter(Boolean);
}

async function tryExtractFromPlayerUrl(browser, match, pbParam) {
    const page = await browser.newPage();
    await page.setUserAgent(DEFAULT_USER_AGENT);
    await page.setViewport({ width: 1280, height: 720 });

    // Block heavy non-essential tracker/ad domains for maximum speed
    await page.setRequestInterception(true);
    page.on('request', req => {
        const u = req.url();
        const type = req.resourceType();
        if (
            type === 'font' ||
            u.includes('google-analytics') ||
            u.includes('googletagmanager') ||
            u.includes('mc.yandex') ||
            u.includes('hm.baidu') ||
            u.includes('ads.') ||
            u.includes('membodiamillitics')
        ) {
            req.abort().catch(() => {});
            return;
        }
        req.continue().catch(() => {});
    });

    const b64 = Buffer.from(`matchId=${match.matchId}&mtText=${match.category}&siteKey=8tigoals&skptNum=3rd`).toString('base64');
    const iframeUrl = `${DEFAULT_PLAYER_HOST}/live.html?_pa=${encodeURIComponent(b64)}&_pb=${pbParam}`;

    await page.setExtraHTTPHeaders({
        'Referer': match.href && match.href.startsWith('http') ? match.href : DEFAULT_REFERER_SITE
    });

    let streamUrl = null;

    page.on('request', req => {
        const u = req.url();
        if ((u.includes('.m3u8') || u.includes('/app/c')) && !streamUrl) {
            streamUrl = u;
        }
    });

    page.on('response', res => {
        const u = res.url();
        if ((u.includes('.m3u8') || u.includes('/app/c')) && !streamUrl) {
            streamUrl = u;
        }
    });

    try {
        await page.goto(iframeUrl, { waitUntil: 'domcontentloaded', timeout: 18000 }).catch(() => {});

        for (let i = 0; i < 8; i++) {
            if (streamUrl) break;
            if (i === 0 || i === 3 || i === 5) {
                try {
                    await page.click('button, .vjs-big-play-button, .play-button, video, #player, .dplayer-video-wrap');
                    await page.evaluate(() => {
                        const v = document.querySelector('video');
                        if (v) v.play().catch(() => {});
                    });
                } catch (e) {}
            }
            await new Promise(r => setTimeout(r, 1000));
        }
    } catch (e) {
        // Ignore timeout/eval noise
    } finally {
        await page.close().catch(() => {});
    }

    return {
        streamUrl,
        referer: iframeUrl,
        userAgent: DEFAULT_USER_AGENT
    };
}

async function extractStreamForMatch(browser, match) {
    let result = await tryExtractFromPlayerUrl(browser, match, 4);
    if (!result.streamUrl && match.hasChannel) {
        result = await tryExtractFromPlayerUrl(browser, match, 1);
    }
    return result;
}

async function processInBatches(items, batchSize, fn) {
    const results = [];
    for (let i = 0; i < items.length; i += batchSize) {
        const batch = items.slice(i, i + batchSize);
        const batchRes = await Promise.all(batch.map(fn));
        results.push(...batchRes);
    }
    return results;
}

function isCacheFresh(filePath) {
    if (!fs.existsSync(filePath)) return false;
    try {
        const stat = fs.statSync(filePath);
        const ageMs = Date.now() - stat.mtimeMs;
        if (ageMs > CACHE_MAX_AGE_MS) return false;
        const content = fs.readFileSync(filePath, 'utf-8');
        return content.includes('#EXTINF') && !content.includes('livesport_standby');
    } catch (e) {
        return false;
    }
}

async function main() {
    console.log('============================================================');
    console.log('Memulai LiveSports808 Multi-Sport Scraper...');
    console.log('============================================================');

    let apiResult = await fetchMatchesFromApi();

    const browser = await puppeteer.launch({
        headless: 'new',
        args: [
            '--no-sandbox',
            '--disable-setuid-sandbox',
            '--disable-dev-shm-usage',
            '--disable-gpu',
            '--autoplay-policy=no-user-gesture-required',
            '--window-size=1280,720'
        ]
    });

    let liveMatches = apiResult ? apiResult.liveMatches : [];
    const upcomingMatches = apiResult ? apiResult.upcomingMatches : [];

    if (!apiResult) {
        console.log('[INFO] API tidak tersedia, menggunakan Puppeteer DOM fallback...');
        liveMatches = await scrapeLiveMatchesFromDomFallback(browser);
    }

    console.log(`[INFO] Memproses ${liveMatches.length} pertandingan LIVE (paralel x${MAX_CONCURRENT_TABS}):`);
    liveMatches.forEach((m, idx) => {
        console.log(`  ${idx + 1}. [${m.sport}] ${m.fullTitle} (ID: ${m.matchId})`);
    });

    const capturedMatches = [];

    await processInBatches(liveMatches, MAX_CONCURRENT_TABS, async (m) => {
        const res = await extractStreamForMatch(browser, m);
        if (res && res.streamUrl) {
            console.log(`  [OK] [${m.sport}] ${m.fullTitle}`);
            capturedMatches.push({
                ...m,
                streamUrl: res.streamUrl,
                referer: res.referer,
                userAgent: res.userAgent
            });
        } else {
            console.log(`  [SKIP] [${m.sport}] ${m.fullTitle} (stream belum aktif)`);
        }
    });

    await browser.close().catch(() => {});

    // Preserve recent cache ONLY if API/DOM scraping failed to fetch any schedule
    if (!apiResult && capturedMatches.length === 0 && isCacheFresh(OUTPUT_FILE)) {
        console.log('[PERINGATAN] Gagal mengambil jadwal, mempertahankan cache fresh (< 90 menit) di livesports.m3u.');
        return;
    }

    // Sort by sport priority: Timnas Indonesia -> Football -> Badminton -> Basket
    const groupOrder = {
        '⭐ TIMNAS INDONESIA': 0,
        '⚽ LIVE SEPAK BOLA': 1,
        '🏸 LIVE BADMINTON': 2,
        '🏀 LIVE BASKET': 3
    };
    capturedMatches.sort((a, b) => (groupOrder[a.groupTitle] ?? 9) - (groupOrder[b.groupTitle] ?? 9));

    const playlistEntries = [];
    for (const m of capturedMatches) {
        const cleanTitle = m.fullTitle.replace(/\n+/g, ' ').replace(/\s+/g, ' ').trim();
        const scorePart = m.score ? ` [${m.score}]` : '';
        const stagePart = m.stageLabel && m.stageLabel !== 'LIVE' ? ` - ${m.stageLabel}` : '';
        const displayName = `(LIVE${stagePart}${scorePart}) ${cleanTitle}`;
        const id = `ls808_${m.matchId}`;

        playlistEntries.push(
            `#EXTINF:-1 tvg-id="${id}" tvg-name="${cleanTitle}" tvg-logo="${m.logo}" logo="${m.logo}" group-title="${m.groupTitle}" tvg-country="ID" tvg-language="Indonesian" catchup="false",${displayName}`,
            `#EXTVLCOPT:http-referrer=${m.referer}`,
            `#EXTVLCOPT:http-user-agent=${m.userAgent}`,
            m.streamUrl,
            ''
        );
    }

    // Add Upcoming Matches (Sepak Bola, Badminton, Basket)
    for (const u of upcomingMatches) {
        const cleanTitle = u.fullTitle.replace(/\n+/g, ' ').replace(/\s+/g, ' ').trim();
        const timePart = u.kickoffDisplay ? `[${u.kickoffDisplay}] ` : '';
        const displayName = `${timePart}${cleanTitle}`;
        const id = `ls808_up_${u.matchId}`;
        const grp = u.upcomingGroup || '📅 JADWAL SEPAK BOLA';
        const b64 = Buffer.from(`matchId=${u.matchId}&mtText=${u.category}&siteKey=8tigoals&skptNum=3rd`).toString('base64');
        const upcomingRef = `${DEFAULT_PLAYER_HOST}/live.html?_pa=${encodeURIComponent(b64)}&_pb=4`;

        playlistEntries.push(
            `#EXTINF:-1 tvg-id="${id}" tvg-name="${cleanTitle}" tvg-logo="${u.logo}" logo="${u.logo}" group-title="${grp}" tvg-country="ID" tvg-language="Indonesian" catchup="false",${displayName}`,
            `#EXTVLCOPT:http-referrer=${upcomingRef}`,
            `#EXTVLCOPT:http-user-agent=${DEFAULT_USER_AGENT}`,
            DEFAULT_STANDBY_STREAM,
            ''
        );
    }

    const fullContentLines = [
        '#EXTM3U x-tvg-url="" url-tvg="" tvg-shift="0"',
        '',
        '########################################################',
        '## LIVESPORTS808 LIVE & UPCOMING PLAYLIST',
        '## Sepak Bola | Badminton | Bola Basket',
        '########################################################',
        ''
    ];

    if (playlistEntries.length > 0) {
        fullContentLines.push(...playlistEntries);
    } else {
        fullContentLines.push(
            `#EXTINF:-1 tvg-id="livesport_standby" tvg-name="Live Sports 808 Info" tvg-logo="${DEFAULT_LOGO}" group-title="⚽ LIVE SEPAK BOLA",Live Sports 808 Standby (Belum Ada Siaran Aktif Saat Ini)`,
            `#EXTVLCOPT:http-referrer=${DEFAULT_PLAYER_HOST}/live.html`,
            `#EXTVLCOPT:http-user-agent=${DEFAULT_USER_AGENT}`,
            DEFAULT_STANDBY_STREAM,
            ''
        );
    }

    fs.writeFileSync(OUTPUT_FILE, fullContentLines.join('\n'), 'utf-8');

    // Export structured JSON so generator.py can merge all sports & stats seamlessly
    const exportPayload = {
        updated_at: new Date().toISOString(),
        live_count: capturedMatches.length,
        upcoming_count: upcomingMatches.length,
        live_matches: capturedMatches,
        upcoming_matches: upcomingMatches
    };
    fs.writeFileSync(DATA_JSON_FILE, JSON.stringify(exportPayload, null, 2), 'utf-8');

    console.log(`\n[SUKSES] Menyimpan ${capturedMatches.length} LIVE & ${upcomingMatches.length} UPCOMING ke ${OUTPUT_FILE} & ${DATA_JSON_FILE}`);
    console.log('============================================================');
}

main().catch(err => {
    console.error('[ERROR]', err);
    process.exit(0);
});
