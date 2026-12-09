import { useState } from "react";

export default function Navbar() {
  const [isNavOpen, setIsNavOpen] = useState(false);

  const scrollToSection = (id) => {
    setIsNavOpen(false);
    document.getElementById(id)?.scrollIntoView({
      behavior: "smooth",
    });
  };

  return (
    <nav className="navbar">
      <img
        className="nav-logo"
        src="/logo.png"
        alt="NotAlive logo"
      />

      <div className="nav-right">
        <div className={`nav-links ${isNavOpen ? "open" : ""}`}>
          <button type="button" onClick={() => scrollToSection("about")}>
            About
          </button>

          <button type="button" onClick={() => scrollToSection("achievements")}>
            Achievements
          </button>

          <button type="button" onClick={() => scrollToSection("projects")}>
            Projects
          </button>

          <button type="button" onClick={() => scrollToSection("certificates")}>
            Certs
          </button>

          <button type="button" onClick={() => scrollToSection("writeups")}>
            Write-ups
          </button>

          <button type="button" onClick={() => scrollToSection("contact")}>
            Contact
          </button>
        </div>

        <button
          className={`nav-toggle ${isNavOpen ? "open" : ""}`}
          type="button"
          onClick={() => setIsNavOpen(!isNavOpen)}
          aria-label="Toggle navigation"
          aria-expanded={isNavOpen}
        >
          <span></span>
          <span></span>
          <span></span>
        </button>
      </div>
    </nav>
  );
}
