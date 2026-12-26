import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { ContentSkeleton } from "@/components/page-skeleton";
import { PageTitle } from "@/components/page-title";
import { Tag } from "@/components/tag";
import { buttonVariants } from "@/components/ui/button";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { getProfile, getUsers } from "@/lib/api";
import { label } from "@/lib/format";
import { isAdmin } from "@/lib/roles";

export const metadata: Metadata = { title: "Accounts" };

export default function UsersPage() {
  return (
    <>
      <PageTitle
        title="Accounts"
        note="Who can sign in, and what they can see."
        action={
          <Link href="/users/new" className={buttonVariants({ size: "lg" })}>
            New account
          </Link>
        }
      />
      <Suspense fallback={<ContentSkeleton />}>
        <UserTable />
      </Suspense>
    </>
  );
}

async function UserTable() {
  if (!isAdmin(await getProfile())) notFound();
  const users = await getUsers();
  return (
    <div className="overflow-hidden rounded-lg border-[0.5px] bg-card">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead className="pl-5">Person</TableHead>
            <TableHead>Role</TableHead>
            <TableHead className="hidden sm:table-cell">Regions</TableHead>
            <TableHead className="pr-5">Access</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {users.map((user) => (
            <TableRow key={user.email}>
              <TableCell className="py-3.5 pl-5 whitespace-normal">
                <Link
                  href={`/users/${encodeURIComponent(user.email)}`}
                  className="text-base font-medium text-link decoration-dotted underline-offset-4 hover:underline"
                >
                  {user.full_name}
                </Link>
                <div className="wrap-anywhere text-muted-foreground">{user.email}</div>
              </TableCell>
              <TableCell>{label(user.role)}</TableCell>
              <TableCell className="hidden whitespace-normal sm:table-cell">
                {isAdmin(user) ? "All" : user.regions.map(label).join(", ")}
              </TableCell>
              <TableCell className="pr-5 whitespace-normal">
                {!user.is_active ? (
                  <Tag tone="caution">Turned off</Tag>
                ) : user.must_change_password ? (
                  "Temporary password"
                ) : (
                  "Can sign in"
                )}
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
