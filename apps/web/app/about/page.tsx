export default function AboutPage() {
  return (
    <div className="mx-auto max-w-3xl px-4 py-12 prose">
      <h1>About HouseHunt</h1>
      <p>
        HouseHunt is a free, ad-free housing search platform for the US. We aggregate rental and
        for-sale listings from public APIs and community submissions, and we score each one
        against local market data so you can see at a glance whether a listing is priced fairly,
        underpriced, or overpriced.
      </p>
      <p>
        We don't take money from landlords or advertisers. There are no sponsored listings, no
        promoted results, no tracking, and no account required to browse.
      </p>
      <h2>Fair Housing</h2>
      <p>
        HouseHunt complies with the Fair Housing Act. We do not allow filtering by any protected
        characteristic. If you believe a listing violates fair housing laws, please use the
        "Report" feature on the listing page.
      </p>
    </div>
  );
}
