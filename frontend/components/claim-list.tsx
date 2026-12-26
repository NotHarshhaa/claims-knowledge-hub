import { ClaimTable } from "@/components/claim-table";
import { FilterBar } from "@/components/filter-bar";
import { SelectField, TextField } from "@/components/form-fields";
import { Pagination } from "@/components/pagination";
import { getClaims, getProfile, PAGE_SIZE } from "@/lib/api";
import { OPTIONS } from "@/lib/format";
import { choice, pageNumber, param, type SearchParams } from "@/lib/params";
import { regionsOf } from "@/lib/roles";

/** Claims of one kind, with a search, filters and pages. */
export async function ClaimList({
  kind,
  path,
  searchParams,
  empty,
}: {
  kind: "new" | "historical";
  path: string;
  searchParams: Promise<SearchParams>;
  empty: string;
}) {
  const [params, profile] = await Promise.all([searchParams, getProfile()]);
  const regions = regionsOf(profile);
  const page = pageNumber(params);
  const filters = {
    q: param(params, "q").slice(0, 200),
    line_of_business: choice(params, "line_of_business", OPTIONS.line_of_business),
    region: choice(params, "region", regions),
    sort: choice(params, "sort", ["oldest"]),
  };
  const { items, total } = await getClaims(kind, filters, page);
  const isFiltered = Object.values(filters).some(Boolean);
  if (total === 0 && !isFiltered) return <p>{empty}</p>;
  return (
    <>
      <FilterBar action={path} values={filters}>
        <div className="w-full sm:w-72">
          <TextField
            label="Search"
            name="q"
            type="search"
            maxLength={200}
            placeholder="Words or a reference"
            defaultValue={filters.q}
          />
        </div>
        <div className="w-40">
          <SelectField
            label="Type"
            name="line_of_business"
            options={["", ...OPTIONS.line_of_business]}
            names={{ "": "All types" }}
            defaultValue={filters.line_of_business}
          />
        </div>
        {regions.length > 1 && (
          <div className="w-40">
            <SelectField
              label="Region"
              name="region"
              options={["", ...regions]}
              names={{ "": "All regions" }}
              defaultValue={filters.region}
            />
          </div>
        )}
        <div className="w-40">
          <SelectField
            label="Reported"
            name="sort"
            options={["", "oldest"]}
            names={{ "": "Newest first", oldest: "Oldest first" }}
            defaultValue={filters.sort}
          />
        </div>
      </FilterBar>
      {total === 0 ? (
        <p>No claims match. Try fewer words, or clear the filters.</p>
      ) : (
        <>
          {items.length > 0 && <ClaimTable claims={items} kind={kind} />}
          <Pagination
            page={page}
            pageSize={PAGE_SIZE}
            total={total}
            path={path}
            filters={filters}
          />
        </>
      )}
    </>
  );
}
