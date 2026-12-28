const domain = document.getElementById('domain');

if (domain) {
  const means = JSON.parse(document.getElementById('scenario-means').textContent);
  const bars = document.querySelectorAll('.bars li');
  domain.addEventListener('change', () => {
    means[Number(domain.value)].forEach((value, index) => {
      bars[index].querySelector('strong').textContent = value.toFixed(2);
      bars[index].querySelector('.bar').style.width = `${((value - 1) / 6) * 100}%`;
    });
  });

  document.getElementById('download-scores').addEventListener('click', () => {
    const csv = JSON.parse(document.getElementById('scores-csv').textContent);
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'cyberempath-scores.csv';
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
}
