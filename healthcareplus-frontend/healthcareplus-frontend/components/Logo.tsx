import Image from "next/image";

/**
 * Genki Services logo: the green cross-and-G mark plus the name as live text, so it
 * stays sharp at any size and reads well on both light and dark backgrounds.
 * To use your final artwork, replace public/logo-mark.svg (keep the file name).
 */
const SIZES = {
  md: {
    mark: "h-10 w-10 sm:h-11 sm:w-11",
    text: "text-[26px] sm:text-[30px]",
    sub: "text-[9px] sm:text-[10.5px]",
    gap: "gap-2.5",
  },
  lg: { mark: "h-11 w-11", text: "text-3xl", sub: "text-[10.5px]", gap: "gap-3" },
  xl: { mark: "h-14 w-14", text: "text-4xl", sub: "text-[12.5px]", gap: "gap-3.5" },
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
  const light = tone === "light";
  return (
    <span className={`inline-flex items-center ${s.gap}`}>
      <Image
        src="/logo-mark.svg"
        alt=""
        width={256}
        height={256}
        priority={priority}
        unoptimized
        className={`${s.mark} shrink-0 object-contain`}
      />
      <span className="flex flex-col leading-none">
        <span
          className={`font-display font-bold tracking-tight ${s.text} ${
            light ? "text-white" : "text-ink"
          }`}
        >
          Genki
        </span>
        <span
          className={`mt-1 font-semibold uppercase tracking-[0.22em] ${s.sub} ${
            light ? "text-white/80" : "text-ink-soft"
          }`}
        >
          Services
        </span>
      </span>
    </span>
  );
}
