const form = document.getElementById("form");
const resultat = document.getElementById("resultat");
const map = L.map("map").setView([48.8566, 2.3522], 12);  // centrée sur Paris
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19,
  attribution: "© les contributeurs d'OpenStreetMap",
}).addTo(map);

let trace = null;  // le trajet actuellement affiché

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  resultat.textContent = "Calcul en cours…";

  if (trace) {
    trace.remove();
    trace = null;
  }

  try {
    const reponse = await fetch("/itineraire", {
      method: "POST",
      body: new FormData(form),
    });
    const data = await reponse.json();

    if (!reponse.ok) {
      resultat.textContent = data.error || "Erreur lors du calcul de l'itinéraire.";
      return;
    }

    resultat.textContent = `${data.depart} → ${data.arrivee} : ${data.distance_km} km`;

    if (Array.isArray(data.coords) && data.coords.length > 0) {
      trace = L.polyline(data.coords, { weight: 5 }).addTo(map);
      if (data.coords.length === 1) {
        map.setView(data.coords[0], 16);
      } else {
        map.fitBounds(trace.getBounds()); // zoome sur le trajet
      }
    }
  } catch {
    resultat.textContent = "Impossible de joindre le serveur, réessaie.";
  }
});
