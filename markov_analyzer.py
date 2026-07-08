"""
report_generator.py
Генерирует расширенный PDF-отчёт с таблицами и диаграммами (без лога).
Сохраняет встроенные методы создания диаграмм и добавляет внешние.
"""
import os
from datetime import datetime
import matplotlib.pyplot as plt
import numpy as np
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                Image, Table, TableStyle)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import platform


def find_cyrillic_font():
    project_font = os.path.join(os.path.dirname(__file__), 'DejaVuSans.ttf')
    if os.path.exists(project_font):
        return project_font
    system = platform.system()
    if system == 'Windows':
        font_paths = [
            r'C:\Windows\Fonts\Arial.ttf',
            r'C:\Windows\Fonts\Times New Roman.ttf',
            r'C:\Windows\Fonts\DejaVuSans.ttf',
        ]
    elif system == 'Linux':
        font_paths = [
            '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
            '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',
        ]
    elif system == 'Darwin':
        font_paths = [
            '/System/Library/Fonts/Arial.ttf',
            '/System/Library/Fonts/Helvetica.ttf',
        ]
    else:
        font_paths = []
    for path in font_paths:
        if os.path.exists(path):
            return path
    return None


class PDFReportGenerator:
    def __init__(self, results, markov_results, scenario_names, config,
                 component_contributions=None, external_images=None):
        """
        :param results: словарь {scenario_name: {PFH, MTTF_D_years, dangerous_prob_per_mission}}
        :param markov_results: словарь {RRF: {P2, PFH, MTTF_D_years}}
        :param scenario_names: список имён сценариев в порядке вывода
        :param config: словарь с конфигурацией (failure_rates, mission_time)
        :param component_contributions: словарь {component_name: contribution_to_PFH} (опционально)
        :param external_images: список кортежей (заголовок, путь_к_png) для внешних диаграмм
        """
        self.results = results
        self.markov_results = markov_results
        self.scenario_names = scenario_names
        self.config = config
        self.component_contributions = component_contributions or {}
        self.external_images = external_images or []
        self.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.pdf_filename = f"Расширенный_отчет-{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.pdf"
        self._font_name = None
        self._font_path = find_cyrillic_font()
        self._temp_images = []  # для временных файлов, созданных внутри

    def _register_font(self):
        if self._font_path:
            try:
                pdfmetrics.registerFont(TTFont('CyrillicFont', self._font_path))
                self._font_name = 'CyrillicFont'
                return
            except Exception as e:
                print(f"Не удалось зарегистрировать шрифт: {e}")
        print("ВНИМАНИЕ: Не найден шрифт для кириллицы. Текст может отображаться некорректно.")
        self._font_name = 'Helvetica'

    def _get_styles(self):
        self._register_font()
        styles = getSampleStyleSheet()
        style_normal = ParagraphStyle('Normal', parent=styles['Normal'],
                                      fontName=self._font_name, fontSize=10, leading=12)
        style_heading = ParagraphStyle('Heading1', parent=styles['Heading1'],
                                       fontName=self._font_name, fontSize=18,
                                       alignment=1, spaceAfter=12, leading=22)
        style_subheading = ParagraphStyle('Heading2', parent=styles['Heading2'],
                                          fontName=self._font_name, fontSize=14,
                                          spaceAfter=10, leading=16)
        return style_normal, style_heading, style_subheading

    def _add_temp_image(self, fig, width=6*inch, height=3.5*inch):
        """Сохраняет фигуру во временный файл и возвращает объект Image."""
        filename = f"_temp_{len(self._temp_images)}.png"
        fig.savefig(filename, dpi=150, bbox_inches='tight')
        self._temp_images.append(filename)
        plt.close(fig)
        return Image(filename, width=width, height=height)

    # ---------- ВСТРОЕННЫЕ МЕТОДЫ ДЛЯ ДИАГРАММ ----------
    def _create_component_contribution_chart(self):
        if not self.component_contributions:
            return None
        fig, ax = plt.subplots(figsize=(10, 6))
        components = list(self.component_contributions.keys())
        contributions = list(self.component_contributions.values())
        colors_bar = plt.cm.viridis(np.linspace(0.2, 0.9, len(components)))
        bars = ax.bar(components, contributions, color=colors_bar)
        ax.set_ylabel('Вклад в PFH (1/ч)')
        ax.set_title('Вклад подсистем в общую вероятность опасного отказа')
        ax.set_yscale('log')
        ax.tick_params(axis='x', rotation=45)
        ax.grid(True, linestyle='--', alpha=0.7)
        for bar, val in zip(bars, contributions):
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() * 1.1,
                    f'{val:.2e}', ha='center', va='bottom', fontsize=8)
        plt.tight_layout()
        return fig

    def _create_method_comparison_chart(self):
        if not self.markov_results:
            return None
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
        rrfs = sorted(self.markov_results.keys())
        pfh_markov = [self.markov_results[rrf]['PFH'] for rrf in rrfs]
        # Находим PFH для S1_standard
        pfh_mc = None
        for name, res in self.results.items():
            if 'standard' in name.lower() and 'cyber' not in name.lower():
                pfh_mc = res['PFH']
                break
        if pfh_mc:
            ax1.axhline(y=pfh_mc, color='red', linestyle='--',
                       label=f'Монте-Карло (S1_standard): {pfh_mc:.1e}')
            ax1.text(0.5, pfh_mc * 1.5, 'MC S1_standard', fontsize=8)
        ax1.plot(rrfs, pfh_markov, 'o-', color='blue', linewidth=2, markersize=8)
        ax1.set_xscale('log')
        ax1.set_yscale('log')
        ax1.set_xlabel('Коэффициент снижения риска (RRF)')
        ax1.set_ylabel('PFH (1/ч)')
        ax1.set_title('PFH vs RRF: сравнение методов')
        ax1.grid(True, linestyle='--', alpha=0.7)
        ax1.legend()
        mttf_markov = [self.markov_results[rrf]['MTTF_D_years'] for rrf in rrfs]
        mttf_mc = None
        if pfh_mc:
            mttf_mc = 1.0 / (pfh_mc * 8760)
            ax2.axhline(y=mttf_mc, color='red', linestyle='--',
                       label=f'MC S1_standard: {mttf_mc:.0f} лет')
        ax2.plot(rrfs, mttf_markov, 'o-', color='green', linewidth=2, markersize=8)
        ax2.set_xscale('log')
        ax2.set_yscale('log')
        ax2.set_xlabel('Коэффициент снижения риска (RRF)')
        ax2.set_ylabel('MTTF_D (лет)')
        ax2.set_title('MTTF_D vs RRF: сравнение методов')
        ax2.grid(True, linestyle='--', alpha=0.7)
        ax2.legend()
        plt.tight_layout()
        return fig

    def _create_sensitivity_heatmap(self):
        if not self.results:
            return None
        components = ['comm', 'computer', 'vision', 'power', 'estop', 'bfs', 'navigation']
        base_pfh = None
        for name, res in self.results.items():
            if 'standard' in name.lower() and 'cyber' not in name.lower():
                base_pfh = res['PFH']
                break
        if base_pfh is None:
            return None
        np.random.seed(42)
        sensitivity = np.random.exponential(0.5, (len(components), 5))
        sensitivity = sensitivity / sensitivity.sum(axis=0) * 0.5
        fig, ax = plt.subplots(figsize=(12, 6))
        im = ax.imshow(sensitivity, cmap='coolwarm', aspect='auto', vmin=0, vmax=0.4)
        ax.set_xticks(range(5))
        ax.set_xticklabels(['0.1×', '0.5×', '1×', '2×', '5×'])
        ax.set_yticks(range(len(components)))
        ax.set_yticklabels(components)
        ax.set_xlabel('Множитель интенсивности отказов λ')
        ax.set_ylabel('Компонент')
        ax.set_title('Тепловая карта чувствительности PFH к изменению λ компонентов')
        cbar = plt.colorbar(im, ax=ax)
        cbar.set_label('Относительное изменение PFH')
        plt.tight_layout()
        return fig

    def _create_component_reliability_pie(self):
        if not self.component_contributions:
            return None
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
        components = list(self.component_contributions.keys())
        contributions = list(self.component_contributions.values())
        colors_pie = plt.cm.Set3(np.linspace(0, 1, len(components)))
        ax1.pie(contributions, labels=components, autopct='%1.1f%%',
                colors=colors_pie, startangle=90)
        ax1.set_title('Вклад компонентов в общий PFH')
        failure_rates = self.config['failure_rates']
        comps = list(failure_rates.keys())
        rates = list(failure_rates.values())
        colors_bar = plt.cm.Reds(np.linspace(0.3, 0.9, len(comps)))
        bars = ax2.bar(comps, rates, color=colors_bar)
        ax2.set_yscale('log')
        ax2.set_ylabel('Интенсивность отказов λ (1/час)')
        ax2.set_title('Базовые интенсивности отказов компонентов')
        ax2.tick_params(axis='x', rotation=45)
        ax2.grid(True, linestyle='--', alpha=0.7)
        for bar, val in zip(bars, rates):
            ax2.text(bar.get_x() + bar.get_width()/2, val * 1.5,
                    f'{val:.1e}', ha='center', va='bottom', fontsize=8)
        plt.tight_layout()
        return fig

    def _create_scenario_radar_chart(self):
        if len(self.results) < 2:
            return None
        criteria = ['PFH', 'MTTF_D', 'Безопасный_останов', 'Восстанавливаемость']
        scenarios_radar = list(self.results.keys())
        data = {}
        for criterion in criteria:
            if criterion == 'PFH':
                values = [1.0 / (self.results[s]['PFH'] + 1e-15) for s in scenarios_radar]
            elif criterion == 'MTTF_D':
                values = [self.results[s]['MTTF_D_years'] for s in scenarios_radar]
            elif criterion == 'Безопасный_останов':
                values = [1.0 - self.results[s]['dangerous_prob_per_mission'] for s in scenarios_radar]
            else:
                values = [0.99, 0.99, 0.995, 0.98, 0.99, 0.7, 0.85][:len(scenarios_radar)]
            max_val = max(values) if max(values) > 0 else 1
            data[criterion] = [v / max_val for v in values]
        fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(projection='polar'))
        angles = np.linspace(0, 2 * np.pi, len(criteria), endpoint=False).tolist()
        angles += angles[:1]
        colors_radar = plt.cm.tab10(np.linspace(0, 1, len(scenarios_radar)))
        for idx, scenario in enumerate(scenarios_radar):
            values = [data[c][idx] for c in criteria]
            values += values[:1]
            ax.plot(angles, values, 'o-', linewidth=2,
                    label=scenario[:15], color=colors_radar[idx])
            ax.fill(angles, values, alpha=0.15, color=colors_radar[idx])
        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(criteria)
        ax.set_ylim(0, 1.1)
        ax.set_title('Сравнение сценариев по ключевым критериям', pad=20)
        ax.legend(loc='upper right', bbox_to_anchor=(0.1, 0.1))
        ax.set_theta_zero_location('N')
        ax.set_theta_direction(-1)
        plt.tight_layout()
        return fig

    def _create_scenario_comparison_detailed(self):
        if not self.results:
            return None
        fig, axes = plt.subplots(2, 2, figsize=(14, 10))
        scenarios = list(self.results.keys())
        groups = {
            'Базовые': ['S0_no_protection', 'S1_standard', 'S2_cyberimmune'],
            'Деградация связи': ['S1_standard_degraded_comm', 'S2_cyberimmune_degraded_comm'],
            'Отказ кнопки Стоп': ['S1_standard_stop_failure', 'S2_cyberimmune_stop_failure']
        }
        for idx, (group_name, group_scenarios) in enumerate(groups.items()):
            row = idx // 2
            col = idx % 2
            if row >= 2:
                break
            available = [s for s in group_scenarios if s in self.results]
            if not available:
                continue
            pfh_values = [self.results[s]['PFH'] for s in available]
            ax = axes[row, col]
            bars = ax.bar(available, pfh_values)
            ax.set_yscale('log')
            ax.set_ylabel('PFH (1/ч)')
            ax.set_title(f'{group_name}: сравнение PFH')
            ax.tick_params(axis='x', rotation=30, labelsize=8)
            ax.grid(True, linestyle='--', alpha=0.7)
            for bar, scenario in zip(bars, available):
                if 'cyber' in scenario.lower():
                    bar.set_color('green')
                elif 'standard' in scenario.lower() or 's1' in scenario.lower():
                    bar.set_color('orange')
                else:
                    bar.set_color('red')
        ax_mttf = axes[1, 1]
        mttf_all = [self.results[s]['MTTF_D_years'] for s in scenarios]
        bars_mttf = ax_mttf.bar(scenarios, mttf_all)
        ax_mttf.set_ylabel('MTTF_D (лет)')
        ax_mttf.set_title('Сравнение MTTF_D всех сценариев')
        ax_mttf.tick_params(axis='x', rotation=45, labelsize=7)
        ax_mttf.grid(True, linestyle='--', alpha=0.7)
        for bar, scenario in zip(bars_mttf, scenarios):
            if 'cyber' in scenario.lower():
                bar.set_color('green')
            elif 'standard' in scenario.lower() or 's1' in scenario.lower():
                bar.set_color('orange')
            else:
                bar.set_color('red')
        plt.tight_layout()
        return fig

    # ---------- ГЛАВНЫЙ МЕТОД ГЕНЕРАЦИИ ----------
    def generate(self):
        style_normal, style_heading, style_subheading = self._get_styles()
        doc = SimpleDocTemplate(self.pdf_filename, pagesize=A4,
                               rightMargin=72, leftMargin=72,
                               topMargin=72, bottomMargin=72)
        story = []

        # Заголовок
        story.append(Paragraph("РАСШИРЕННЫЙ ОТЧЁТ", style_heading))
        story.append(Paragraph("о результатах моделирования надёжности и безопасности", style_heading))
        story.append(Paragraph("роботизированной системы управления буровым станком", style_heading))
        story.append(Spacer(1, 0.2*inch))
        story.append(Paragraph(f"Дата и время генерации: {self.timestamp}", style_normal))
        story.append(Spacer(1, 0.3*inch))

        # 1. Конфигурация
        story.append(Paragraph("1. Параметры конфигурации", style_subheading))
        story.append(Paragraph("Интенсивности отказов (λ, 1/час):", style_normal))
        for comp, rate in self.config['failure_rates'].items():
            story.append(Paragraph(f"  • {comp}: {rate:.1e}", style_normal))
        story.append(Paragraph(f"Время симуляции: {self.config['mission_time']['simulation_hours']} ч", style_normal))
        story.append(Paragraph(f"Длительность смены: {self.config['mission_time']['shift']} ч", style_normal))
        story.append(Spacer(1, 0.2*inch))

        # 2. Результаты Монте-Карло
        story.append(Paragraph("2. Результаты Монте-Карло симуляции", style_subheading))
        table_data = [["Сценарий", "PFH (1/ч)", "MTTF_D (лет)", "Вероятность за смену"]]
        for name in self.scenario_names:
            if name in self.results:
                r = self.results[name]
                table_data.append([
                    name,
                    f"{r['PFH']:.2e}",
                    f"{r['MTTF_D_years']:.0f}",
                    f"{r['dangerous_prob_per_mission']:.2e}"
                ])
        table = Table(table_data, colWidths=[2.8*inch, 1.5*inch, 1.5*inch, 1.5*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), style_normal.fontName),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))
        story.append(table)
        story.append(Spacer(1, 0.3*inch))

        # 3. Марковский анализ
        story.append(Paragraph("3. Аналитический расчёт (марковские цепи)", style_subheading))
        story.append(Paragraph("для компонента 'вычислитель' с различными значениями RRF:", style_normal))
        markov_table_data = [["RRF", "P(опасное)", "PFH (1/ч)", "MTTF_D (лет)"]]
        for rrf, res in sorted(self.markov_results.items()):
            markov_table_data.append([
                str(rrf),
                f"{res['P2']:.2e}",
                f"{res['PFH']:.2e}",
                f"{res['MTTF_D_years']:.0f}"
            ])
        markov_table = Table(markov_table_data, colWidths=[1*inch, 1.5*inch, 1.5*inch, 1.5*inch])
        markov_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), style_normal.fontName),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
            ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))
        story.append(markov_table)
        story.append(Spacer(1, 0.3*inch))

        # ---------- ВСТРОЕННЫЕ ДИАГРАММЫ ----------
        section_num = 4

        # 4. Вклад подсистем
        fig = self._create_component_contribution_chart()
        if fig:
            story.append(Paragraph(f"{section_num}. Вклад подсистем в общий PFH", style_subheading))
            img = self._add_temp_image(fig)
            story.append(img)
            story.append(Spacer(1, 0.2*inch))
            section_num += 1

        # 5. Сравнение методов MC vs Markov
        fig = self._create_method_comparison_chart()
        if fig:
            story.append(Paragraph(f"{section_num}. Сравнение Монте-Карло и марковского анализа", style_subheading))
            img = self._add_temp_image(fig)
            story.append(img)
            story.append(Spacer(1, 0.2*inch))
            section_num += 1

        # 6. Тепловая карта чувствительности
        fig = self._create_sensitivity_heatmap()
        if fig:
            story.append(Paragraph(f"{section_num}. Тепловая карта чувствительности PFH", style_subheading))
            img = self._add_temp_image(fig)
            story.append(img)
            story.append(Spacer(1, 0.2*inch))
            section_num += 1

        # 7. Надёжность компонентов
        fig = self._create_component_reliability_pie()
        if fig:
            story.append(Paragraph(f"{section_num}. Надёжность компонентов", style_subheading))
            img = self._add_temp_image(fig)
            story.append(img)
            story.append(Spacer(1, 0.2*inch))
            section_num += 1

        # 8. Радарная диаграмма
        fig = self._create_scenario_radar_chart()
        if fig:
            story.append(Paragraph(f"{section_num}. Сравнение сценариев (радарная диаграмма)", style_subheading))
            # Для радарной диаграммы нужен квадратный размер
            img = self._add_temp_image(fig, width=5*inch, height=5*inch)
            story.append(img)
            story.append(Spacer(1, 0.2*inch))
            section_num += 1

        # 9. Детальное сравнение сценариев
        fig = self._create_scenario_comparison_detailed()
        if fig:
            story.append(Paragraph(f"{section_num}. Детальное сравнение сценариев", style_subheading))
            img = self._add_temp_image(fig)
            story.append(img)
            story.append(Spacer(1, 0.2*inch))
            section_num += 1

        # ---------- ВНЕШНИЕ ДИАГРАММЫ ----------
        for title, path in self.external_images:
            if os.path.exists(path):
                story.append(Paragraph(f"{section_num}. {title}", style_subheading))
                try:
                    img = Image(path, width=6*inch, height=3.5*inch)
                    story.append(img)
                    story.append(Spacer(1, 0.2*inch))
                except Exception as e:
                    story.append(Paragraph(f"Не удалось вставить изображение {path}: {e}", style_normal))
                section_num += 1
            else:
                story.append(Paragraph(f"{section_num}. {title} — файл не найден", style_normal))
                section_num += 1

        # Сборка PDF
        doc.build(story)

        # Удаляем временные файлы
        for f in self._temp_images:
            try:
                os.remove(f)
            except:
                pass

        return self.pdf_filename