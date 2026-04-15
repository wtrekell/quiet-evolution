// SketchSpark — Refinement editor
const {useState: useRefState} = React;

function RefineView({selectedIdx, strategies, labels, goBack, density}) {
  const strategyKey = strategies[selectedIdx];
  const Mock = MOCKS[strategyKey].render;
  const [panel, setPanel] = useRefState('ai'); // ai | tokens | layers | inspect
  const [prompt, setPrompt] = useRefState('');
  const [history, setHistory] = useRefState([
    {id: 0, label: 'Generated from overview.png', time: '2m ago', cur: false},
    {id: 1, label: `Selected "${labels[selectedIdx]}"`, time: 'now', cur: true},
  ]);

  const quickEdits = [
    'More whitespace',
    'Larger typography',
    'Swap donut for bar chart',
    'Make the hero number bigger',
    'Reduce to 3 KPIs',
    'Add a filter bar',
  ];

  return (
    <div style={{display: 'grid', gridTemplateColumns: '220px 1fr 340px', height: '100%', overflow: 'hidden'}}>
      {/* LEFT: layers / history */}
      <div
        style={{
          background: 'var(--qe-bg-elev)',
          borderRight: '1px solid var(--qe-border)',
          padding: 14,
          overflow: 'auto',
        }}
      >
        <div className='eyebrow'>Layers</div>
        <div style={{marginTop: 8}}>
          {['Top nav', 'KPI row', 'Main chart', 'Sources table', 'Footer'].map((l, i) => (
            <div
              key={l}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 8,
                padding: '6px 8px',
                borderRadius: 4,
                background: i === 2 ? 'var(--qe-teal-soft)' : 'transparent',
                fontSize: 12,
                cursor: 'pointer',
                color: i === 2 ? 'var(--qe-teal-dark)' : 'var(--qe-fg-1)',
              }}
            >
              <Icon name='layers' size={12} />
              <span>{l}</span>
              {i === 2 && <span style={{marginLeft: 'auto', fontSize: 10, color: 'var(--qe-teal)'}}>selected</span>}
            </div>
          ))}
        </div>

        <div className='eyebrow' style={{marginTop: 18}}>
          History
        </div>
        <div style={{marginTop: 8, position: 'relative'}}>
          <div
            style={{position: 'absolute', left: 6, top: 6, bottom: 6, width: 2, background: 'var(--qe-rule-soft)'}}
          />
          {history.map((h) => (
            <div key={h.id} style={{display: 'flex', gap: 10, padding: '6px 0', position: 'relative'}}>
              <span
                style={{
                  width: 14,
                  height: 14,
                  borderRadius: '50%',
                  background: h.cur ? 'var(--qe-cedar)' : 'var(--qe-sage)',
                  border: '2px solid var(--qe-bg-elev)',
                  flexShrink: 0,
                  marginTop: 2,
                }}
              />
              <div style={{flex: 1}}>
                <div style={{fontSize: 12, color: 'var(--qe-fg-1)'}}>{h.label}</div>
                <div style={{fontSize: 10, color: 'var(--qe-fg-3)'}}>{h.time}</div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* CENTER: canvas */}
      <div style={{display: 'flex', flexDirection: 'column', background: 'var(--qe-bg-sunken)', overflow: 'hidden'}}>
        <div
          style={{
            padding: '10px 16px',
            display: 'flex',
            alignItems: 'center',
            gap: 10,
            borderBottom: '1px solid var(--qe-border)',
            background: 'var(--qe-bg)',
          }}
        >
          <button className='btn btn-ghost' onClick={goBack}>
            <Icon name='chevL' size={14} /> Results
          </button>
          <span className='chip'>{labels[selectedIdx]}</span>
          <span className='chip ghost'>{strategyKey}</span>
          <div style={{flex: 1}} />
          <div className='toolbar-grp'>
            <button className='tb active'>100%</button>
            <button className='tb'>fit</button>
            <button className='tb'>200%</button>
          </div>
          <button className='btn btn-outline'>
            <Icon name='eye' size={14} /> Preview
          </button>
          <button className='btn btn-accent'>
            <Icon name='download' size={14} /> Export
          </button>
        </div>
        <div style={{flex: 1, overflow: 'auto', padding: 28, display: 'grid', placeItems: 'start center'}}>
          <div style={{width: '100%', maxWidth: 1080}}>
            <MockFrame>
              <Mock />
            </MockFrame>
            {/* selection overlay hint */}
            <div
              style={{
                marginTop: 10,
                fontSize: 11,
                color: 'var(--qe-fg-3)',
                fontFamily: 'var(--qe-font-mono)',
                textAlign: 'center',
              }}
            >
              canvas · 1440 × 900 · 12-col grid · editing "Main chart"
            </div>
          </div>
        </div>
      </div>

      {/* RIGHT: AI assist panel */}
      <div
        style={{
          background: 'var(--qe-bg-elev)',
          borderLeft: '1px solid var(--qe-border)',
          display: 'flex',
          flexDirection: 'column',
          overflow: 'hidden',
        }}
      >
        <div style={{display: 'flex', borderBottom: '1px solid var(--qe-border)'}}>
          {[
            ['ai', 'AI assist'],
            ['tokens', 'Tokens'],
            ['inspect', 'Inspect'],
          ].map(([v, l]) => (
            <button
              key={v}
              onClick={() => setPanel(v)}
              style={{
                flex: 1,
                padding: '10px 0',
                border: 'none',
                background: 'transparent',
                cursor: 'pointer',
                fontSize: 12,
                color: panel === v ? 'var(--qe-teal)' : 'var(--qe-fg-2)',
                borderBottom: `2px solid ${panel === v ? 'var(--qe-teal)' : 'transparent'}`,
                fontWeight: panel === v ? 600 : 400,
                fontFamily: 'inherit',
              }}
            >
              {l}
            </button>
          ))}
        </div>

        {panel === 'ai' && (
          <div style={{padding: 16, overflow: 'auto', display: 'flex', flexDirection: 'column', gap: 14}}>
            <div>
              <div className='eyebrow' style={{marginBottom: 8}}>
                Adjust with a prompt
              </div>
              <div
                style={{
                  background: 'var(--qe-bg)',
                  border: '1px solid var(--qe-border)',
                  borderRadius: 8,
                  padding: 10,
                }}
              >
                <textarea
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  placeholder="Describe a change. 'Make the chart taller and add a moving average.'"
                  style={{
                    width: '100%',
                    border: 'none',
                    outline: 'none',
                    background: 'transparent',
                    color: 'var(--qe-fg-1)',
                    fontFamily: 'inherit',
                    fontSize: 13,
                    resize: 'none',
                    minHeight: 64,
                  }}
                />
                <div style={{display: 'flex', alignItems: 'center', gap: 8, marginTop: 6}}>
                  <span className='chip ghost' style={{fontSize: 10}}>
                    scope · main chart
                  </span>
                  <div style={{flex: 1}} />
                  <button className='btn btn-primary' style={{padding: '5px 10px', fontSize: 12}}>
                    <Icon name='sparkle' size={12} /> Apply <span className='kbd'>⌘⏎</span>
                  </button>
                </div>
              </div>
            </div>

            <div>
              <div className='eyebrow' style={{marginBottom: 8}}>
                Quick edits
              </div>
              <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 6}}>
                {quickEdits.map((q) => (
                  <button
                    key={q}
                    style={{
                      padding: '7px 10px',
                      fontSize: 12,
                      textAlign: 'left',
                      background: 'var(--qe-bg)',
                      border: '1px solid var(--qe-border)',
                      borderRadius: 6,
                      cursor: 'pointer',
                      color: 'var(--qe-fg-1)',
                      fontFamily: 'inherit',
                    }}
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <div className='eyebrow' style={{marginBottom: 8}}>
                Regenerate with variant
              </div>
              <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 6}}>
                {['faithful', 'grid', 'editorial', 'minimal'].map((s) => (
                  <button
                    key={s}
                    style={{
                      padding: '8px 10px',
                      fontSize: 12,
                      textAlign: 'left',
                      background: s === strategyKey ? 'var(--qe-teal-soft)' : 'var(--qe-bg)',
                      border: `1px solid ${s === strategyKey ? 'var(--qe-teal)' : 'var(--qe-border)'}`,
                      borderRadius: 6,
                      cursor: 'pointer',
                      color: 'var(--qe-fg-1)',
                      fontFamily: 'inherit',
                      display: 'flex',
                      alignItems: 'center',
                      gap: 8,
                    }}
                  >
                    <Icon name='refresh' size={11} /> {s}
                  </button>
                ))}
              </div>
            </div>

            <div
              style={{
                marginTop: 4,
                padding: 10,
                borderLeft: '3px solid var(--qe-sage)',
                background: 'var(--qe-sage-soft)',
                borderRadius: '0 6px 6px 0',
              }}
            >
              <div
                style={{
                  fontSize: 11,
                  color: 'var(--qe-sage-deep)',
                  textTransform: 'uppercase',
                  letterSpacing: '0.1em',
                  fontWeight: 500,
                }}
              >
                Accessibility
              </div>
              <div
                style={{
                  fontFamily: 'var(--qe-font-serif)',
                  fontStyle: 'italic',
                  fontSize: 14,
                  color: 'var(--qe-ink)',
                  marginTop: 2,
                }}
              >
                "Contrast on the cedar series is 3.9 — below AA. Consider darkening to #9B4430."
              </div>
            </div>
          </div>
        )}

        {panel === 'tokens' && (
          <div style={{padding: 16, overflow: 'auto'}}>
            <div className='eyebrow' style={{marginBottom: 8}}>
              design-tokens.json
            </div>
            <div style={{fontSize: 11, color: 'var(--qe-fg-2)', marginBottom: 10}}>acme-analytics · synced 2m ago</div>

            <div className='eyebrow' style={{marginTop: 10}}>
              Colors
            </div>
            <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 6, marginTop: 8}}>
              {[
                ['primary', '#46758C'],
                ['secondary', '#7DA195'],
                ['surface', '#FFFEFA'],
                ['on-surface', '#3A3A3A'],
                ['error', '#B25334'],
                ['success', '#7DA195'],
              ].map(([n, c]) => (
                <div
                  key={n}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: 8,
                    padding: '5px 6px',
                    background: 'var(--qe-bg)',
                    borderRadius: 4,
                    fontSize: 11,
                  }}
                >
                  <span
                    style={{
                      width: 14,
                      height: 14,
                      borderRadius: 3,
                      background: c,
                      border: '1px solid var(--qe-border)',
                    }}
                  />
                  <span style={{color: 'var(--qe-fg-1)'}}>{n}</span>
                  <span
                    style={{
                      marginLeft: 'auto',
                      fontFamily: 'var(--qe-font-mono)',
                      color: 'var(--qe-fg-3)',
                      fontSize: 10,
                    }}
                  >
                    {c}
                  </span>
                </div>
              ))}
            </div>

            <div className='eyebrow' style={{marginTop: 14}}>
              Type
            </div>
            <div style={{fontSize: 11, color: 'var(--qe-fg-2)', marginTop: 6, fontFamily: 'var(--qe-font-mono)'}}>
              <div>heading-1 · Lora 700 · 32 / 1.2</div>
              <div>heading-2 · Lora 600 · 24 / 1.3</div>
              <div>body · Fira Sans 400 · 16 / 1.5</div>
              <div>caption · Fira Sans 400 · 12 / 1.4</div>
            </div>

            <div className='eyebrow' style={{marginTop: 14}}>
              Spacing
            </div>
            <div style={{display: 'flex', gap: 4, marginTop: 6}}>
              {[4, 8, 16, 24, 32, 48].map((v) => (
                <div key={v} style={{textAlign: 'center'}}>
                  <div style={{width: v, height: 24, background: 'var(--qe-teal)', borderRadius: 2}} />
                  <div style={{fontSize: 9, fontFamily: 'var(--qe-font-mono)', color: 'var(--qe-fg-3)', marginTop: 2}}>
                    {v}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {panel === 'inspect' && (
          <div style={{padding: 16, overflow: 'auto', fontSize: 12}}>
            <div className='eyebrow' style={{marginBottom: 8}}>
              Selection · main chart
            </div>
            {[
              ['width', '900px'],
              ['height', '324px'],
              ['padding', '20px 20px 32px'],
              ['radius', '6px'],
              ['bg', 'surface'],
              ['border', 'ink-whisper'],
              ['axis', 'sage · 1px dashed'],
              ['series-1', 'teal · 2.5px'],
              ['series-2', 'cedar · 2px'],
            ].map(([k, v]) => (
              <div
                key={k}
                style={{
                  display: 'flex',
                  padding: '4px 0',
                  borderBottom: '1px dashed var(--qe-border)',
                  fontFamily: 'var(--qe-font-mono)',
                  fontSize: 11,
                }}
              >
                <span style={{flex: 1, color: 'var(--qe-fg-2)'}}>{k}</span>
                <span style={{color: 'var(--qe-teal)'}}>{v}</span>
              </div>
            ))}
            <div className='eyebrow' style={{marginTop: 14}}>
              A11y
            </div>
            <div style={{display: 'flex', flexDirection: 'column', gap: 4, marginTop: 6}}>
              <div style={{display: 'flex', alignItems: 'center', gap: 8, fontSize: 11}}>
                <span style={{color: 'var(--qe-sage-deep)'}}>✓</span>
                <span>body contrast 7.2 (AAA)</span>
              </div>
              <div style={{display: 'flex', alignItems: 'center', gap: 8, fontSize: 11}}>
                <span style={{color: 'var(--qe-cedar)'}}>!</span>
                <span>series-2 contrast 3.9 (below AA)</span>
              </div>
              <div style={{display: 'flex', alignItems: 'center', gap: 8, fontSize: 11}}>
                <span style={{color: 'var(--qe-sage-deep)'}}>✓</span>
                <span>all controls ≥ 24×24</span>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

Object.assign(window, {RefineView});
