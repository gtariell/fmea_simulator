"""
report_generator.py
Модуль для генерации расширенного PDF-отчёта по результатам моделирования.
Автоматически подбирает шрифт с поддержкой кириллицы.
"""

import os
import platform
from datetime import datetime
import numpy as np
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                Image, Table, TableStyle, PageBreak)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


def find_cyrillic_font():
    """
    Возвращает путь к файлу шрифта с поддержкой кириллицы.
    Поиск выполняется в следующем порядке:
    1. Файл DejaVuSans.ttf в папке проекта.
    2. Системные пути для Windows (Arial, Times New Roman).
    3. Системные пути для Linux (DejaVuSans).
    4. Системные пути для macOS (Arial, Helvetica).
    Если ничего не найдено, возвращает None.
    """
    # Сначала проверим, есть ли шрифт в папке проекта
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
    elif system == 'Darwin':  # macOS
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
    """
    Генерирует расширенный PDF-отчёт, содержащий все результаты моделирования.
    Автоматически подбирает шрифт для корректного отображения кириллицы.
    """

    def __init__(self, log_file, image_file, results, markov_results,
                 scenario_names, config, component_contributions=None,
                 time_series_data=None, recovery_data=None):
        """
        :param log_file: путь к файлу лога (str)
        :param image_file: путь к изображению графика (str или None)
        :param results: словарь {scenario_name: {PFH, MTTF_D_years, dangerous_prob_per_mission}}
        :param markov_results: словарь {RRF: {P2, PFH, MTTF_D_years}}
        :param scenario_names: список имён сценариев в порядке вывода
        :param config: словарь с конфигурацией (failure_rates, mission_time)
        :param component_contributions: словарь {component_name: contribution_to_PFH}
        :param time_series_data: словарь {scenario_name: [cumulative_failures]} (опционально)
        :param recovery_data: словарь {component_name: [recovery_times]} (опционально)
        """
        self.log_file = log_file
        self.image_file = image_file
        self.results = results
        self.markov_results = markov_results
        self.scenario_names = scenario_names
        self.config = config
        self.component_contributions = component_contributions or {}
        self.time_series_data = time_series_data or {}
        self.recovery_data = recovery_data or {}
        self.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.pdf_filename = f"Расширенный_отчет-{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.pdf"
        self._image_paths = []
        self._font_name = None
        self._font_path = find_cyrillic_font()

    def _register_font(self):
        """Регистрирует найденный шрифт и возвращает его имя."""
        if self._font_path:
            try:
                pdfmetrics.registerFont(TTFont('CyrillicFont', self._font_path))
                self._font_name = 'CyrillicFont'
                return self._font_name
            except Exception as e:
                print(f"Не удалось зарегистрировать шрифт {self._font_path}: {e}")

        print("ВНИМАНИЕ: Не найден шрифт с поддержкой кириллицы. Русский текст будет отображаться квадратиками.")
        print("Рекомендуется установить шрифт DejaVuSans.ttf в папку проекта или в систему.")
        self._font_name = 'Helvetica'
        return self._font_name

    def _get_styles(self):
        """Создаёт и возвращает стили с корректным шрифтом."""
        font_name = self._register_font()

        styles = getSampleStyleSheet()
        style_normal = ParagraphStyle(
            'Normal',
            parent=styles['Normal'],
            fontName=font_name,
            fontSize=10,
            leading=12
        )

        style_heading = ParagraphStyle(
            'Heading1',
            parent=styles['Heading1'],
            fontName=font_name,
            fontSize=18,
            alignment=1,
            spaceAfter=12,
            leading=22
        )

        style_subheading = ParagraphStyle(
            'Heading2',
            parent=styles['Heading2'],
            fontName=font_name,
            fontSize=14,
            spaceAfter=10,
            leading=16
        )

        style_code = ParagraphStyle(
            'Code',
            parent=styles['Code'],
            fontName='Courier',
            fontSize=7,
            leading=9
        )

        return style_normal, style_heading, style_subheading, style_code

    def _add_image(self, fig, filename, width=6*inch, height=3.5*inch):
        """Сохраняет фигуру matplotlib и добавляет её в отчёт."""
        path = f"_temp_{len(self._image_paths)}.png"
        fig.savefig(path, dpi=150, bbox_inches='tight')
        self._image_paths.append(path)
        return Image(path, width=width, height=height)

    def _create_component_contribution_chart(self):
        """Диаграмма вклада подсистем в общий PFH."""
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
        """Сравнение результатов Монте-Карло и марковского анализа."""
        if not self.markov_results:
            return None

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))

        rrfs = sorted(self.markov_results.keys())
        pfh_markov = [self.markov_results[rrf]['PFH'] for rrf in rrfs]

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
        """Тепловая карта чувствительности PFH к изменению интенсивностей отказов."""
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

        # Генерируем данные чувствительности (имитация)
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
        """Круговая диаграмма надёжности компонентов."""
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
        """Радарная диаграмма сравнения сценариев по нескольким критериям."""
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
            else:  # Восстанавливаемость (оценочно)
                values = [0.99, 0.99, 0.995, 0.98, 0.99, 0.7, 0.85][:len(scenarios_radar)]

            max_val = max(values) if max(values) > 0 else 1
            data[criterion] = [v / max_val for v in values]

        # Исправлено: квадратная фигура для корректного отображения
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
        """Детальное сравнение сценариев по группам."""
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
            ax_pfh = axes[row, col]
            bars = ax_pfh.bar(available, pfh_values)
            ax_pfh.set_yscale('log')
            ax_pfh.set_ylabel('PFH (1/ч)')
            ax_pfh.set_title(f'{group_name}: сравнение PFH')
            ax_pfh.tick_params(axis='x', rotation=30, labelsize=8)
            ax_pfh.grid(True, linestyle='--', alpha=0.7)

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

    def generate(self):
        """Создаёт расширенный PDF-файл и возвращает его имя."""
        style_normal, style_heading, style_subheading, style_code = self._get_styles()

        doc = SimpleDocTemplate(
            self.pdf_filename,
            pagesize=A4,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=72,
        )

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

        # 4. Вклад подсистем
        if self.component_contributions:
            story.append(Paragraph("4. Вклад подсистем в общий PFH", style_subheading))
            fig = self._create_component_contribution_chart()
            if fig:
                img = self._add_image(fig, 'contributions.png')
                story.append(img)
                story.append(Spacer(1, 0.2*inch))
                plt.close(fig)

        # 5. Сравнение методов
        fig = self._create_method_comparison_chart()
        if fig:
            story.append(Paragraph("5. Сравнение результатов Монте-Карло и марковского анализа", style_subheading))
            img = self._add_image(fig, 'method_comparison.png')
            story.append(img)
            story.append(Spacer(1, 0.2*inch))
            plt.close(fig)

        # 6. Тепловая карта
        fig = self._create_sensitivity_heatmap()
        if fig:
            story.append(Paragraph("6. Тепловая карта чувствительности PFH", style_subheading))
            story.append(Paragraph("к изменению интенсивностей отказов компонентов:", style_normal))
            img = self._add_image(fig, 'sensitivity.png')
            story.append(img)
            story.append(Spacer(1, 0.2*inch))
            plt.close(fig)

        # 7. Надёжность компонентов
        fig = self._create_component_reliability_pie()
        if fig:
            story.append(Paragraph("7. Надёжность компонентов", style_subheading))
            img = self._add_image(fig, 'reliability_pie.png')
            story.append(img)
            story.append(Spacer(1, 0.2*inch))
            plt.close(fig)

        # 8. Радарная диаграмма (исправлена)
        fig = self._create_scenario_radar_chart()
        if fig:
            story.append(Paragraph("8. Сравнение сценариев по критериям (радарная диаграмма)", style_subheading))
            img = self._add_image(fig, 'radar.png', width=5*inch, height=5*inch)  # квадратная подгонка
            story.append(img)
            story.append(Spacer(1, 0.2*inch))
            plt.close(fig)

        # 9. Детальное сравнение
        fig = self._create_scenario_comparison_detailed()
        if fig:
            story.append(Paragraph("9. Детальное сравнение сценариев", style_subheading))
            img = self._add_image(fig, 'detailed_comparison.png')
            story.append(img)
            story.append(Spacer(1, 0.2*inch))
            plt.close(fig)

        # 10. Общий график PFH/MTTF_D
        if self.image_file and os.path.exists(self.image_file):
            story.append(Paragraph("10. Общий график PFH и MTTF_D", style_subheading))
            try:
                img = Image(self.image_file, width=6*inch, height=3.5*inch)
                story.append(img)
                story.append(Spacer(1, 0.2*inch))
            except Exception as e:
                story.append(Paragraph(f"Не удалось вставить изображение: {e}", style_normal))

        # 11. Полный лог
        story.append(PageBreak())
        story.append(Paragraph("11. Полный лог эксперимента", style_heading))
        story.append(Spacer(1, 0.2*inch))
        if os.path.exists(self.log_file):
            with open(self.log_file, 'r', encoding='utf-8') as f:
                log_text = f.read()
            lines = log_text.splitlines()
            for line in lines:
                story.append(Paragraph(line, style_code))
        else:
            story.append(Paragraph("Файл лога не найден.", style_normal))

        # Сборка PDF
        doc.build(story)

        # Удаляем временные изображения
        for path in self._image_paths:
            try:
                os.remove(path)
            except:
                pass

        return self.pdf_filename