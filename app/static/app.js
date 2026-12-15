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
  const reponse = await fetch("/itineraire", {
    method: "POST",
    body: new FormData(form),
  });
  const data = await reponse.json();
  
    if (!reponse.ok) {
    resultat.textContent = data.error;
    return;
  }
  resultat.textContent = `${data.depart} → ${data.arrivee} : ${data.distance_km} km`;

  if (trace) trace.remove();                       // efface l'ancien trajet
  trace = L.polyline(data.trace, { weight: 5 }).addTo(map);
  map.fitBounds(trace.getBounds());                // zoome sur le trajet

});
