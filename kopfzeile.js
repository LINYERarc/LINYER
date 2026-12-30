// Kopfzeile beim Runterscrollen ausblenden, beim Hochscrollen wieder zeigen
(function () {
    var kopf = document.querySelector('.linyer-tab');
    if (!kopf) return;
    var zuletzt = window.scrollY;
    window.addEventListener('scroll', function () {
        var y = window.scrollY;
        if (Math.abs(y - zuletzt) < 5) return;
        kopf.classList.toggle('versteckt', y > zuletzt && y > kopf.offsetHeight);
        zuletzt = y;
    }, { passive: true });
})();
