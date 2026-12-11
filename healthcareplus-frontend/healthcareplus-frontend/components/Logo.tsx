import Image from "next/image";

/**
 * Jeevan logo: the green cross-and-J mark plus the name as live text, so it
 * stays sharp at any size and reads well on both light and dark backgrounds.
 */
const SIZES = {
  md: { mark: "h-10 w-10 sm:h-11 sm:w-11", text: "text-[26px] sm:text-[30px]", gap: "gap-2.5" },
  lg: { mark: "h-11 w-11", text: "text-3xl", gap: "gap-3" },
  xl: { mark: "h-14 w-14", text: "text-4xl", gap: "gap-3.5" },
} as const;

export default function Logo({
  size = "md",
  tone = "dark",
  priority = false,
}: {
  size?: keyof typeof SIZES;
  /** "dark" = navy text for light backgrounds, "light" = white text for dark backgrounds. */
  tone?: "dark" | "light";
  priority?: boolean;
}) {
  const s = SIZES[size];
  return (
    <span className={`inline-flex items-center ${s.gap}`}>
      <Image
        src="/logo-mark.png"
        alt=""
        width={256}
        height={256}
        priority={priority}
        className={`${s.mark} shrink-0 object-contain`}
      />
      <span
        className={`font-display font-bold leading-none tracking-tight ${s.text} ${
          tone === "light" ? "text-white" : "text-ink"
        }`}
      >
        Jeevan
      </span>
    </span>
  );
}
