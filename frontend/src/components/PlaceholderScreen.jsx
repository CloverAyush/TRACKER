export default function PlaceholderScreen({ title, description }) {
  return <section className="placeholder-screen"><div className="section-heading"><span aria-hidden="true">›</span><h1>{title}</h1><i /></div><div className="state-message">{description.toUpperCase()}</div></section>
}
