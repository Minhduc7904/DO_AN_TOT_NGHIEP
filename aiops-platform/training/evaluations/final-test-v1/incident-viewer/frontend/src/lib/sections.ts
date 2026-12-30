import { useEffect, useState } from 'react';

/** Cuộn tới một phần của trang và đưa tiêu điểm vào tiêu đề của nó, để phím Tab và trình đọc màn hình
 * đi tiếp từ đó. Địa chỉ sau dấu # đã dùng cho tên sự cố nên không dùng liên kết neo. */
export function goTo(id: string) {
  const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const section = document.getElementById(id);
  section?.querySelector<HTMLElement>('h1, h2')?.focus({ preventScroll: true });
  section?.scrollIntoView({ behavior: still ? 'auto' : 'smooth', block: 'start' });
}

/** Phần đang xem: phần cuối cùng có mép trên đã qua vạch đọc. */
export function useSection(ids: readonly string[]) {
  const [active, setActive] = useState(ids[0]);
  const key = ids.join(' ');
  useEffect(() => {
    const follow = () => {
      // Đang cuộn tới phần vừa bấm: giữ phần đó sáng, không nhấp nháy qua các phần ở giữa.
      if (Date.now() < quietUntil) return;
      const { innerHeight, scrollY } = window;
      const remaining = document.documentElement.scrollHeight - innerHeight - scrollY;
      // Gần cuối trang vạch hạ dần xuống mép dưới, vì các phần cuối không bao giờ cuộn lên được tới nó.
      const line = Math.max(innerHeight * 0.4, innerHeight - remaining);
      const topOf = (id: string) => document.getElementById(id)?.getBoundingClientRect().top;
      const names = key.split(' ');
      const reached = topOf(names.filter((id) => (topOf(id) ?? line) < line).at(-1) ?? names[0]);
      // Hai phần nằm cạnh nhau thì ngang nhau: giữ phần người dùng đã bấm.
      const level = names.filter((id) => topOf(id) === reached);
      setActive((now) => (level.includes(now) ? now : (level[0] ?? names[0])));
    };
    window.addEventListener('scroll', follow, { passive: true });
    return () => window.removeEventListener('scroll', follow);
  }, [key]);
  const open = (id: string) => {
    quietUntil = Date.now() + 900;
    setActive(id);
    goTo(id);
  };
  return [active, open] as const;
}

let quietUntil = 0;
