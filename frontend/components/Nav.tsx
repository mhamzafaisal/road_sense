"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";

const links = [["/", "Capture"], ["/map", "Map"], ["/reports", "Reports"]];

export default function Nav() {
  const path = usePathname();
  return (
    <header className="sticky top-0 z-[1100] border-b border-kerb bg-road/95 backdrop-blur">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-2 px-4 py-3">
        <Link href="/" className="flex items-center gap-2 text-2xl font-black">
          <span className="grid h-9 w-9 place-items-center rounded-lg bg-lane">
            <span className="h-6 w-1 bg-[repeating-linear-gradient(#181a1f_0_6px,transparent_6px_9px)]" />
          </span>
          RoadSense
        </Link>
        <nav className="flex w-full gap-1 rounded-xl bg-slab p-1 sm:w-auto">
          {links.map(([href, label]) => (
            <Link key={href} href={href} aria-current={path === href ? "page" : undefined}
              className={`flex-1 rounded-lg px-5 py-2.5 text-center font-semibold ${path === href ? "bg-lane text-black" : "hover:bg-kerb"}`}>
              {label}
            </Link>
          ))}
        </nav>
      </div>
    </header>
  );
}
