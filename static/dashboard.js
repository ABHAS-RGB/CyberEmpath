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

  document.getElementById('download-scores')?.addEventListener('click', () => {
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

const demoData = document.getElementById('demo-data');
if (demoData) {
 const rows = JSON.parse(demoData.textContent), nat = document.getElementById('nat-filter'), age = document.getElementById('age-filter');
 for (const [select,key] of [[nat,'nationality'],[age,'age']]) for (const value of [...new Set(rows.map(r=>r[key]))].sort()) { const o=document.createElement('option'); o.value=value; o.textContent=value; select.append(o); }
 function aggregate(data,key) { const m=new Map(); for(const r of data){ const v=m.get(r[key]) || {count:0,sums:Array(6).fill(0)}; v.count+=r.count; r.sums.forEach((s,i)=>v.sums[i]+=s); m.set(r[key],v); } return [...m.entries()].sort((a,b)=>a[0].localeCompare(b[0])); }
 function chart(id,groups,total){ const el=document.getElementById(id); el.replaceChildren(); for(const [label,v] of groups){const line=document.createElement('div'); line.className='demo-line'; const text=document.createElement('div'); text.textContent=`${label}: ${v.count}`; const meter=document.createElement('progress'); meter.max=total||1; meter.value=v.count; meter.setAttribute('aria-label',label); line.append(text,meter); el.append(line);} }
 function render(){const selected=rows.filter(r=>(!nat.value||r.nationality===nat.value)&&(!age.value||r.age===age.value)); const total=selected.reduce((n,r)=>n+r.count,0); document.getElementById('demo-count').textContent=`${total} responses in visible selection`; const groups=aggregate(selected,'nationality'); chart('nat-chart',groups,total); chart('age-chart',aggregate(selected,'age'),total); const body=document.querySelector('#demo-table tbody'); body.replaceChildren(); for(const [label,v] of groups){const tr=document.createElement('tr'); for(const x of [label,v.count,...v.sums.map(s=>(s/v.count).toFixed(2))]){const td=document.createElement('td');td.textContent=x;tr.append(td);}body.append(tr);} }
 nat.addEventListener('change',render); age.addEventListener('change',render); render();
}

// Only synthetic PCA points are rendered; legend changes visibility locally.
document.querySelectorAll('[data-cluster-toggle]').forEach(toggle => {
  toggle.addEventListener('change', () => {
    document.querySelectorAll('[data-cluster-point]').forEach(point => {
      if (point.dataset.clusterPoint === toggle.dataset.clusterToggle) {
        point.style.display = toggle.checked ? '' : 'none';
      }
    });
  });
});

for(const form of document.querySelectorAll("[data-confirm-delete]")) form.addEventListener("submit", e => { if(!window.confirm("Delete this saved analysis?")) e.preventDefault(); });
