import Link from "next/link";

import { RuleList } from "@/components/studio";
import { Button } from "@/components/ui/button";

/** The Rule Studio's start: add a reading, or find a rule. */
export function AdminHome() {
  return (
    <div className="grid gap-6">
      <div className="flex flex-wrap items-center gap-2">
        <Button asChild>
          <Link href="/dashboard/rule/quick">Add a reading</Link>
        </Button>
        <Button variant="outline" asChild>
          <Link href="/dashboard/rule/new">New rule (advanced)</Link>
        </Button>
      </div>
      <RuleList />
    </div>
  );
}
