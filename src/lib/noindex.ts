import raw from '../data/noindex.json';

/**
 * noindex 名单 —— 由 `scripts/score-posts.py` 生成，不要手改。
 *
 * 背景：AdSense 于 2026-11 以「低价值内容 + 网站行为：导航」拒绝本站审核，
 * 根因是 2026-05 ~ 2026-10 期间每天 3-5 篇的批量产出（537 篇共用 5 套模板）。
 * 整改策略：保留核心精选集（约 183 篇），其余页面 noindex 并从全站导航与
 * sitemap 中移除，但页面本身保持 200 可访问，避免产生死链。
 *
 * 重新生成：
 *   python3 scripts/score-posts.py --out src/data/noindex.json
 * 调整力度：
 *   python3 scripts/score-posts.py --scale 1.5 --out src/data/noindex.json
 */
const NOINDEX = new Set<string>((raw as { noindex: string[] }).noindex);

export const NOINDEX_COUNT = NOINDEX.size;

export function isNoindex(slug: string): boolean {
  return NOINDEX.has(slug);
}

/** 过滤掉 noindex 文章，用于所有列表型页面与相关推荐。 */
export function visibleOnly<T extends { slug: string }>(posts: T[]): T[] {
  return posts.filter((p) => !NOINDEX.has(p.slug));
}
