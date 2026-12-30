const known = new Map<number, (element: HTMLElement | null) => void>();

/** Màn hình hẹp: hình rộng hơn khung thì cuộn sẵn tới chỗ đáng xem, ở phần `fraction` của chiều ngang.
 * Dùng làm `ref`. React gọi lại ref mỗi khi hàm đổi, nên cùng một chỗ phải trả cùng một hàm; không thì
 * hình tự cuộn về mỗi lần vẽ lại. */
export function scrollTo(fraction: number) {
  const center =
    known.get(fraction) ??
    ((element: HTMLElement | null) => {
      if (element) element.scrollLeft = fraction * element.scrollWidth - element.clientWidth / 2;
    });
  known.set(fraction, center);
  return center;
}
