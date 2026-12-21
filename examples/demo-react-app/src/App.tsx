import React from "react";

export function App({ user = "Developer" }: { user?: string }) {
  return (
    <main className="app-shell">
      <header>
        <h1>Welcome to SynapseTranslate</h1>
        <p>Manage your localization files without leaving your machine.</p>
      </header>
      <section>
        <input type="text" placeholder="Search translation keys..." aria-label="Search keys" />
        <button type="button" title="Run incremental sync">Sync locales</button>
      </section>
      <footer>
        <small>Signed in as {user}</small>
      </footer>
    </main>
  );
}
