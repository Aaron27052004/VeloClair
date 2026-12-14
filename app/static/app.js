const form = document.getElementById("form");
const resultat = document.getElementById("resultat");

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  resultat.textContent = "Calcul en cours…";
  const reponse = await fetch("/itineraire", {
    method: "POST",
    body: new FormData(form),
  });
  const data = await reponse.json();
  resultat.textContent = reponse.ok
    ? `${data.depart} → ${data.arrivee} : ${data.distance_km} km`
    : data.error;
});
