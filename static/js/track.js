(function () {
  var cards = document.querySelectorAll(".step");
  var liveScore = document.getElementById("live-score");
  var liveNa = document.getElementById("live-na");
  var liveBar = document.getElementById("live-bar");

  function update() {
    var completed = 0, applicable = 0, na = 0;
    cards.forEach(function (card) {
      var naRadio = card.querySelector('input.mode-radio[value="na"]');
      var isNa = card.dataset.conditional === "1" && naRadio && naRadio.checked;
      var done = card.querySelector(".done-box").checked;
      card.classList.toggle("is-na", !!isNa);
      card.classList.toggle("is-done", !isNa && done);
      if (isNa) { na++; return; }
      applicable++;
      if (done) completed++;
    });
    var pct = applicable ? completed / applicable * 100 : 0;
    if (liveScore) liveScore.textContent = completed + " / " + applicable + " activities · " + (applicable ? pct.toFixed(1) + "%" : "–");
    if (liveNa) liveNa.textContent = na + " N/A";
    if (liveBar) {
      liveBar.style.width = pct + "%";
      liveBar.parentNode.setAttribute("aria-valuenow", Math.round(pct));
    }
  }

  cards.forEach(function (card) {
    card.querySelectorAll(".mode-radio").forEach(function (radio) {
      radio.addEventListener("change", function () {
        var isNa = card.querySelector('input.mode-radio[value="na"]').checked;
        card.querySelector(".done-wrap").hidden = isNa;
        var note = card.querySelector(".na-note");
        if (note) note.hidden = !isNa;
        update();
      });
    });
    card.querySelector(".done-box").addEventListener("change", update);
  });
  update();
})();
